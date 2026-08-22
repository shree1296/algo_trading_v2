"""
Enterprise startup launcher for backend_v2.

This module is the single supported entrypoint for backend_v2. It preserves the
existing lifecycle and architectural wiring while centralizing startup,
validation, reporting, and browser launch behavior.
"""

from __future__ import annotations

import json
import logging
import os
import shutil
import subprocess
import sys
import threading
import time
import urllib.request
import webbrowser
from pathlib import Path
from typing import Any
from urllib.error import HTTPError, URLError

import uvicorn
from starlette.routing import WebSocketRoute


logger = logging.getLogger(__name__)


# =============================================================================
# PROJECT ROOT CONFIGURATION
# =============================================================================

ROOT_DIR = Path(__file__).resolve().parents[1]

if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))


# =============================================================================
# APPLICATION IMPORTS
# =============================================================================

from backend_v2.core.application_lifecycle import app_lifecycle
from backend_v2.config import load_environment, settings
from backend_v2.core.application import create_app
from backend_v2.core.event_bus import event_bus


# =============================================================================
# EXCEPTIONS
# =============================================================================

class StartupError(RuntimeError):
    """Raised when backend_v2 cannot complete a validated startup."""


# =============================================================================
# MAIN ENTRYPOINT
# =============================================================================

def main() -> None:
    """Start backend_v2 through the enterprise launcher."""

    startup_started = time.monotonic()

    load_environment()

    print(f"DEBUG: ENVIRONMENT={os.getenv('ENVIRONMENT')}")
    print(
        f"DEBUG: ENABLE_DEBUG_ENDPOINTS="
        f"{os.getenv('ENABLE_DEBUG_ENDPOINTS')}"
    )

    host = os.getenv(
        "BACKEND_V2_HOST",
        "127.0.0.1",
    )

    port = int(
        os.getenv(
            "BACKEND_V2_PORT",
            os.getenv("PORT", "8000"),
        )
    )

    startup_timeout = float(
        os.getenv(
            "BACKEND_V2_STARTUP_TIMEOUT",
            "180",
        )
    )

    report_path = (
        Path(__file__).resolve().parent
        / "docs"
        / "ENTERPRISE_STARTUP_REPORT.md"
    )

    print("[START] Starting backend_v2 enterprise launcher")
    print(f"[HOST] Host: {host}:{port}")
    print("[CONFIG] Using existing lifecycle/bootstrap wiring only")

    app = create_app()

    report: dict[str, Any] = {
        "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
        "host": host,
        "port": port,
        "startup_timeout_seconds": startup_timeout,
        "initialization_order": [
            "Environment validation",
            "Configuration loading",
            "Dependency injection initialization",
            "Repository initialization",
            "Lifecycle initialization",
            "Event Bus initialization",
            "Scheduler initialization",
            "Layer registration",
            "Runtime validation",
            "FastAPI startup",
            "WebSocket startup",
            "Frontend launch",
            "Health validation",
            "Startup summary",
        ],
        "timings": {},
        "registered_services": [],
        "registered_layers": [],
        "scheduler_jobs": [],
        "event_bus_subscribers": [],
        "repositories": [],
        "health_status": {},
        "fastapi_routes": [],
        "websocket_status": {},
        "frontend_status": {},
        "route_checks": [],
        "warnings": [],
        "errors": [],
        "status": "STARTING",
    }

    server = _start_server(
        app,
        host=host,
        port=port,
    )

    frontend_process: Any | None = None

    try:

        # ---------------------------------------------------------------------
        # WAIT FOR APPLICATION LIFECYCLE
        # ---------------------------------------------------------------------

        lifecycle_manager = _wait_for_lifecycle(
            app,
            startup_timeout,
        )

        report["timings"]["lifecycle_ready_seconds"] = round(
            time.monotonic() - startup_started,
            3,
        )

        health_url = f"http://{host}:{port}/health"
        docs_url = f"http://{host}:{port}/docs"

        monitoring_url = (
            f"http://{host}:{port}"
            "/api/v1/monitoring/health"
        )

        shadow_dashboard_url = (
            f"http://{host}:{port}"
            "/api/v1/shadow/dashboard"
        )

        # ---------------------------------------------------------------------
        # RUNTIME VALIDATION
        # ---------------------------------------------------------------------

        report["timings"]["health_check_seconds"] = round(
            time.monotonic() - startup_started,
            3,
        )

        validation_errors, validation_warnings = _validate_runtime(
            app,
            lifecycle_manager,
        )

        report["errors"].extend(validation_errors)
        report["warnings"].extend(validation_warnings)

        # ---------------------------------------------------------------------
        # FRONTEND STARTUP
        # ---------------------------------------------------------------------

        frontend_status = _launch_frontend_if_available(
            ROOT_DIR,
            host,
            startup_timeout,
        )

        frontend_process = frontend_status.get("process")

        if isinstance(frontend_status, dict):

            frontend_status = dict(frontend_status)

            if frontend_process is not None:

                frontend_status["process_pid"] = getattr(
                    frontend_process,
                    "pid",
                    None,
                )

                frontend_status["process"] = None

        report["frontend_status"] = frontend_status

        if frontend_status.get("status") != "READY":

            report["warnings"].append(
                frontend_status.get("reason")
                or "Frontend startup was not completed"
            )

        # ---------------------------------------------------------------------
        # BACKEND ROUTE VALIDATION
        # ---------------------------------------------------------------------

        route_checks = _verify_backend_routes(
            host,
            port,
            startup_timeout,
        )

        report["route_checks"] = route_checks

        failed_route_checks = [
            item
            for item in route_checks
            if item.get("status") != "PASS"
        ]

        if failed_route_checks:

            report["warnings"].extend(
                (
                    f"Route check failed for {item['path']}: "
                    f"{item.get('error') or item.get('status_code')}"
                )
                for item in failed_route_checks
            )

        # ---------------------------------------------------------------------
        # FATAL VALIDATION FAILURE
        # ---------------------------------------------------------------------

        if validation_errors:

            report["status"] = "FAILED"

            _write_report(
                report_path,
                report,
            )

            print("[FAIL] Startup validation failed:")

            for error in validation_errors:
                print(f"   - {error}")

            raise StartupError(
                "Startup validation failed"
            )

        # ---------------------------------------------------------------------
        # COLLECT STARTUP INFORMATION
        # ---------------------------------------------------------------------

        report["status"] = "READY"

        report["health_status"] = _collect_health_status(
            lifecycle_manager
        )

        report["registered_services"] = _collect_services(
            lifecycle_manager
        )

        report["registered_layers"] = _collect_layers(
            lifecycle_manager
        )

        report["scheduler_jobs"] = _collect_scheduler_jobs(
            lifecycle_manager
        )

        report["event_bus_subscribers"] = list(
            getattr(
                event_bus,
                "subscribers",
                {},
            ).keys()
        )

        report["repositories"] = _collect_repositories(
            lifecycle_manager
        )

        report["fastapi_routes"] = _collect_routes(
            app
        )

        report["websocket_status"] = _collect_websocket_status(
            app
        )

        report["timings"]["startup_complete_seconds"] = round(
            time.monotonic() - startup_started,
            3,
        )

        report["timings"]["server_thread_started"] = True

        _write_report(
            report_path,
            report,
        )

        # ---------------------------------------------------------------------
        # SUCCESS OUTPUT
        # ---------------------------------------------------------------------

        print("[PASS] Startup validation passed")
        print(f"[SWAGGER] Swagger URL: {docs_url}")
        print(f"[HEALTH] Health URL: {health_url}")
        print(f"[MON] Monitoring URL: {monitoring_url}")
        print(
            f"[SHADOW] Shadow Dashboard URL: "
            f"{shadow_dashboard_url}"
        )

        print(
            f"[FRONTEND] Frontend URL: "
            f"{frontend_status.get('url') or 'not available'}"
        )

        print(f"[REPORT] Startup report: {report_path}")

        # ---------------------------------------------------------------------
        # OPTIONAL BROWSER LAUNCH
        # ---------------------------------------------------------------------

        try:

            webbrowser.open(docs_url)

            if frontend_status.get("url"):

                webbrowser.open(
                    frontend_status["url"]
                )

        except Exception as exc:

            print(
                f"[WARN] Browser launch skipped: {exc}"
            )

        # ---------------------------------------------------------------------
        # KEEP APPLICATION RUNNING
        # ---------------------------------------------------------------------

        _wait_for_shutdown(
            server
        )

    except KeyboardInterrupt:

        print("\n[STOP] Shutdown requested")

        app_lifecycle.shutdown()

        server.should_exit = True
        server.force_exit = True

    except Exception as exc:

        report["status"] = "FAILED"

        report["errors"].append(
            str(exc)
        )

        _write_report(
            report_path,
            report,
        )

        raise

    finally:

        try:

            server.should_exit = True
            server.force_exit = True

        except Exception:

            logger.exception(
                "Suppressed exception while stopping backend server"
            )

        if (
            frontend_process is not None
            and hasattr(frontend_process, "poll")
            and frontend_process.poll() is None
        ):

            try:

                frontend_process.terminate()

                frontend_process.wait(
                    timeout=5
                )

            except Exception:

                logger.exception(
                    "Suppressed exception while stopping frontend"
                )


# =============================================================================
# SERVER STARTUP
# =============================================================================

def _start_server(
    app: Any,
    host: str,
    port: int,
) -> uvicorn.Server:

    config = uvicorn.Config(
        app,
        host=host,
        port=port,
        reload=False,
        log_level="info",
        lifespan="on",
    )

    server = uvicorn.Server(
        config
    )

    thread = threading.Thread(
        target=server.run,
        daemon=False,
    )

    thread.start()

    return server


# =============================================================================
# LIFECYCLE WAIT
# =============================================================================

def _wait_for_lifecycle(
    app: Any,
    timeout_seconds: float,
) -> Any:

    deadline = (
        time.monotonic()
        + timeout_seconds
    )

    while time.monotonic() < deadline:

        lifecycle_manager = getattr(
            app.state,
            "lifecycle_manager",
            None,
        )

        if (
            lifecycle_manager is not None
            and getattr(
                lifecycle_manager,
                "_bootstrap_complete",
                False,
            )
        ):

            return lifecycle_manager

        time.sleep(0.25)

    raise StartupError(
        "Timed out waiting for lifecycle initialization"
    )


# =============================================================================
# RUNTIME VALIDATION
# =============================================================================

def _validate_runtime(
    app: Any,
    lifecycle_manager: Any,
) -> tuple[list[str], list[str]]:

    errors: list[str] = []

    warnings: list[str] = []

    if lifecycle_manager is None:

        errors.append(
            "Lifecycle manager is not attached "
            "to the FastAPI app state"
        )

        return errors, warnings

    if not getattr(
        lifecycle_manager,
        "service_registry",
        None,
    ):

        errors.append(
            "Service registry was not created during startup"
        )

    if not getattr(
        lifecycle_manager,
        "dependency_container",
        None,
    ):

        errors.append(
            "Dependency container was not created during startup"
        )

    if not getattr(
        lifecycle_manager,
        "health_manager",
        None,
    ):

        errors.append(
            "Health manager was not created during startup"
        )

    container = getattr(
        lifecycle_manager,
        "dependency_container",
        None,
    )

    if container is not None:

        required_services = [
            "event_bus",
            "scheduler",
            "runtime_manager",
            "service_monitor",
            "prediction_repository",
            "prediction_lifecycle_manager",
            "shadow_report_generator",
            "execution_engine",
        ]

        for service_name in required_services:

            if not container.has(
                service_name
            ):

                errors.append(
                    f"Required service "
                    f"'{service_name}' "
                    f"was not registered"
                )

    if not getattr(
        app,
        "routes",
        None,
    ):

        errors.append(
            "FastAPI routes were not registered"
        )

    websocket_routes = [
        route
        for route in getattr(
            app,
            "routes",
            [],
        )
        if isinstance(
            route,
            WebSocketRoute,
        )
    ]

    if not websocket_routes:

        errors.append(
            "No WebSocket routes were registered"
        )

    # Broker readiness is intentionally non-fatal.
    _broker_errors, broker_warnings = (
        _validate_broker_readiness(
            lifecycle_manager
        )
    )

    warnings.extend(
        _broker_errors
    )

    warnings.extend(
        broker_warnings
    )

    return errors, warnings


# =============================================================================
# BROKER READINESS VALIDATION
# =============================================================================

def _validate_broker_readiness(
    lifecycle_manager: Any,
) -> tuple[list[str], list[str]]:

    """
    Validate broker readiness checks.

    Broker readiness problems are reported as warnings so the application can
    remain available for health checks, dashboards, diagnostics, and other
    non-trading functionality.
    """

    errors: list[str] = []

    warnings: list[str] = []

    market_mode = settings.MARKET_MODE

    is_live = (
        market_mode == "LIVE"
    )

    emit = (
        errors
        if is_live
        else warnings
    )

    label = (
        "FAIL"
        if is_live
        else "WARN"
    )

    # -------------------------------------------------------------------------
    # 1. kiteconnect package
    # -------------------------------------------------------------------------

    try:

        import kiteconnect  # noqa: F401

    except ImportError:

        emit.append(
            f"[{label}] kiteconnect package is not installed"
        )

    # -------------------------------------------------------------------------
    # 2. API KEY
    # -------------------------------------------------------------------------

    if not settings.KITE_API_KEY:

        emit.append(
            f"[{label}] KITE_API_KEY is not set"
        )

    # -------------------------------------------------------------------------
    # 3. API SECRET
    # -------------------------------------------------------------------------

    if not settings.KITE_API_SECRET:

        emit.append(
            f"[{label}] KITE_API_SECRET is not set"
        )

    # -------------------------------------------------------------------------
    # 4. SESSION VALIDATION
    # -------------------------------------------------------------------------

    try:

        from backend_v2.broker.zerodha.session_manager import (
            SessionManager
        )

        if not SessionManager.is_session_valid():

            emit.append(
                f"[{label}] Broker session is invalid or expired"
            )

    except Exception as exc:

        emit.append(
            f"[{label}] Session check failed: {exc}"
        )

    # -------------------------------------------------------------------------
    # 5-7. BROKER SERVICE VALIDATION
    # -------------------------------------------------------------------------

    container = getattr(
        lifecycle_manager,
        "dependency_container",
        None,
    )

    broker_service = None

    if container is not None:

        try:

            from backend_v2.core.dependencies import (
                get_broker_auth_service
            )

            broker_service = (
                get_broker_auth_service()
            )

        except Exception as exc:

            emit.append(
                f"[{label}] "
                f"Cannot resolve broker_auth_service: {exc}"
            )

    if broker_service is not None:

        # PROFILE

        profile_method = getattr(
            broker_service,
            "get_profile",
            None,
        )

        if callable(profile_method):

            try:

                profile_method()

            except Exception as exc:

                emit.append(
                    f"[{label}] "
                    f"Broker get_profile() failed: {exc}"
                )

        else:

            emit.append(
                f"[{label}] "
                f"Broker service has no get_profile()"
            )

        # MARGINS

        margins_method = getattr(
            broker_service,
            "get_margins",
            None,
        )

        if callable(margins_method):

            try:

                margins_method()

            except Exception as exc:

                emit.append(
                    f"[{label}] "
                    f"Broker get_margins() failed: {exc}"
                )

        else:

            emit.append(
                f"[{label}] "
                f"Broker service has no get_margins()"
            )

        # POSITIONS

        positions_method = getattr(
            broker_service,
            "get_positions",
            None,
        )

        if callable(positions_method):

            try:

                positions_method()

            except Exception as exc:

                emit.append(
                    f"[{label}] "
                    f"Broker get_positions() failed: {exc}"
                )

        else:

            emit.append(
                f"[{label}] "
                f"Broker service has no get_positions()"
            )

    else:

        emit.append(
            f"[{label}] Broker auth service is unavailable"
        )

    # -------------------------------------------------------------------------
    # 8. MARKET FEED STATUS
    # -------------------------------------------------------------------------

    registry = getattr(
        lifecycle_manager,
        "service_registry",
        None,
    )

    if registry is not None:

        service_monitor = registry.get(
            "service_monitor"
        )

        if service_monitor is not None:

            broker_status = (
                "DISCONNECTED"
            )

            try:

                services_status = (
                    getattr(
                        service_monitor,
                        "services",
                        {},
                    )
                    or {}
                )

                broker_info = services_status.get(
                    "Broker",
                    {},
                )

                if isinstance(
                    broker_info,
                    dict,
                ):

                    broker_status = broker_info.get(
                        "status",
                        "DISCONNECTED",
                    )

            except Exception:

                logger.exception(
                    "Suppressed exception while reading broker status"
                )

            if broker_status != "CONNECTED":

                emit.append(
                    f"[{label}] "
                    f"MarketFeed not connected "
                    f"(status={broker_status})"
                )

        else:

            emit.append(
                f"[{label}] "
                f"service_monitor not registered"
            )

    # -------------------------------------------------------------------------
    # 9. BROKER ROUTER
    # -------------------------------------------------------------------------

    if container is not None:

        if not container.has(
            "broker_router"
        ):

            emit.append(
                f"[{label}] "
                f"BrokerRouter not initialized "
                f"in dependency container"
            )

    # -------------------------------------------------------------------------
    # 10. EXECUTION ENGINE
    # -------------------------------------------------------------------------

    if container is not None:

        if not container.has(
            "execution_engine"
        ):

            emit.append(
                f"[{label}] "
                f"ExecutionEngine not initialized "
                f"in dependency container"
            )

    return errors, warnings


# =============================================================================
# REPORT COLLECTION
# =============================================================================

def _collect_health_status(
    lifecycle_manager: Any,
) -> dict[str, Any]:

    if (
        lifecycle_manager
        and getattr(
            lifecycle_manager,
            "health_manager",
            None,
        )
    ):

        return (
            lifecycle_manager
            .health_manager
            .health_check()
        )

    return {
        "status": "UNKNOWN"
    }


def _collect_services(
    lifecycle_manager: Any,
) -> list[str]:

    registry = getattr(
        lifecycle_manager,
        "service_registry",
        None,
    )

    if registry is None:
        return []

    return sorted(
        registry.all().keys()
    )


def _collect_layers(
    lifecycle_manager: Any,
) -> list[str]:

    health = getattr(
        lifecycle_manager,
        "health_manager",
        None,
    )

    if health is None:
        return []

    return sorted(
        health.components.keys()
    )


def _collect_scheduler_jobs(
    lifecycle_manager: Any,
) -> list[str]:

    registry = getattr(
        lifecycle_manager,
        "service_registry",
        None,
    )

    if registry is None:
        return []

    scheduler = registry.get(
        "scheduler"
    )

    if scheduler is None:
        return []

    return list(
        getattr(
            scheduler,
            "_jobs",
            {},
        ).keys()
    )


def _collect_repositories(
    lifecycle_manager: Any,
) -> list[str]:

    registry = getattr(
        lifecycle_manager,
        "service_registry",
        None,
    )

    if registry is None:
        return []

    return sorted(
        name
        for name, value in registry.all().items()
        if (
            isinstance(
                name,
                str,
            )
            and (
                name.endswith(
                    "_repository"
                )
                or name.endswith(
                    "repository"
                )
            )
        )
    )


def _collect_routes(
    app: Any,
) -> list[dict[str, Any]]:

    routes: list[dict[str, Any]] = []

    for route in getattr(
        app,
        "routes",
        [],
    ):

        methods = getattr(
            route,
            "methods",
            None,
        )

        path = getattr(
            route,
            "path",
            None,
        )

        if path and methods:

            methods_list = sorted(
                method
                for method in methods
                if method not in {
                    "HEAD",
                    "OPTIONS",
                }
            )

            routes.append(
                {
                    "path": path,
                    "methods": methods_list,
                }
            )

    return routes


def _collect_websocket_status(
    app: Any,
) -> dict[str, Any]:

    websocket_routes = [
        route
        for route in getattr(
            app,
            "routes",
            [],
        )
        if isinstance(
            route,
            WebSocketRoute,
        )
    ]

    return {
        "route_count": len(
            websocket_routes
        ),
        "routes": [
            getattr(
                route,
                "path",
                "",
            )
            for route in websocket_routes
        ],
    }


# =============================================================================
# FRONTEND LAUNCH
# =============================================================================

def _launch_frontend_if_available(
    root_dir: Path,
    host: str,
    startup_timeout: float,
) -> dict[str, Any]:

    candidates = [
        root_dir / "frontend",
        root_dir / "frontend_v2",
    ]

    for candidate in candidates:

        if (
            candidate.exists()
            and (
                candidate
                / "package.json"
            ).exists()
        ):

            return _launch_frontend(
                candidate,
                host,
                startup_timeout,
            )

    return {
        "status": "SKIPPED",
        "reason": (
            "No frontend directory with "
            "package.json was found"
        ),
        "url": None,
        "process": None,
    }


def _launch_frontend(
    frontend_dir: Path,
    host: str,
    startup_timeout: float,
) -> dict[str, Any]:

    executable = _detect_package_manager()

    if executable is None:

        return {
            "status": "SKIPPED",
            "reason": (
                "No supported Node package manager was found"
            ),
            "url": None,
            "process": None,
        }

    frontend_host = os.getenv(
        "FRONTEND_HOST",
        host,
    )

    frontend_port = int(
        os.getenv(
            "FRONTEND_PORT",
            "5173",
        )
    )

    command = _build_frontend_command(
        executable,
        frontend_host,
        frontend_port,
    )

    if not command:

        return {
            "status": "SKIPPED",
            "reason": (
                "Unable to build a frontend startup command"
            ),
            "url": None,
            "process": None,
        }

    try:

        process = subprocess.Popen(
            command,
            cwd=frontend_dir,
            env={
                **os.environ,
                "BROWSER": "none",
                "CI": "1",
            },
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=True,
        )

    except OSError as exc:

        return {
            "status": "FAILED",
            "reason": (
                f"Could not start frontend: {exc}"
            ),
            "url": None,
            "process": None,
        }

    url = (
        f"http://{frontend_host}:{frontend_port}"
    )

    if _wait_for_http(
        url,
        timeout_seconds=startup_timeout,
    ):

        return {
            "status": "READY",
            "reason": (
                "Frontend started successfully"
            ),
            "url": url,
            "process": process,
        }

    if process.poll() is None:

        try:

            process.terminate()

            process.wait(
                timeout=5
            )

        except Exception:

            logger.exception(
                "Suppressed exception while stopping frontend"
            )

    return {
        "status": "FAILED",
        "reason": (
            f"Frontend did not become reachable at {url}"
        ),
        "url": url,
        "process": None,
    }


def _detect_package_manager() -> str | None:

    for candidate in (
        "pnpm",
        "yarn",
        "npm",
    ):

        for executable in (
            candidate,
            f"{candidate}.cmd",
            f"{candidate}.exe",
        ):

            binary = shutil.which(
                executable
            )

            if binary:
                return binary

    return None


def _build_frontend_command(
    executable: str,
    host: str,
    port: int,
) -> list[str]:

    binary_name = (
        Path(executable)
        .name
        .lower()
    )

    if os.name == "nt":

        base_command = [
            "cmd.exe",
            "/c",
            executable,
        ]

    else:

        base_command = [
            executable
        ]

    if binary_name.startswith(
        "pnpm"
    ):

        return [
            *base_command,
            "dev",
            "--host",
            host,
            "--port",
            str(port),
        ]

    if binary_name.startswith(
        "yarn"
    ):

        return [
            *base_command,
            "dev",
            "--host",
            host,
            "--port",
            str(port),
        ]

    if binary_name.startswith(
        "npm"
    ):

        return [
            *base_command,
            "run",
            "dev",
            "--",
            "--host",
            host,
            "--port",
            str(port),
        ]

    return []


# =============================================================================
# HTTP WAIT
# =============================================================================

def _wait_for_http(
    url: str,
    timeout_seconds: float = 10.0,
) -> bool:

    deadline = (
        time.monotonic()
        + timeout_seconds
    )

    while time.monotonic() < deadline:

        try:

            request = urllib.request.Request(
                url,
                headers={
                    "User-Agent":
                        "backend_v2-launcher"
                },
            )

            with urllib.request.urlopen(
                request,
                timeout=2,
            ) as response:

                return (
                    response.status < 500
                )

        except (
            HTTPError,
            URLError,
            TimeoutError,
            ConnectionError,
        ):

            time.sleep(0.5)

    return False


# =============================================================================
# BACKEND ROUTE VALIDATION
# =============================================================================

def _verify_backend_routes(
    host: str,
    port: int,
    timeout_seconds: float,
) -> list[dict[str, Any]]:

    base_url = (
        f"http://{host}:{port}"
    )

    endpoints = [
        (
            "/docs",
            "swagger",
        ),
        (
            "/openapi.json",
            "openapi",
        ),
        (
            "/health",
            "health",
        ),
        (
            "/api/v1/system/health",
            "system_health",
        ),
        (
            "/api/v1/shadow/dashboard",
            "shadow_dashboard",
        ),
    ]

    results: list[dict[str, Any]] = []

    for path, label in endpoints:

        item = {
            "path": path,
            "label": label,
            "status": "FAILED",
            "status_code": None,
            "url": (
                f"{base_url}{path}"
            ),
        }

        try:

            request = urllib.request.Request(
                item["url"],
                headers={
                    "User-Agent":
                        "backend_v2-launcher"
                },
            )

            with urllib.request.urlopen(
                request,
                timeout=timeout_seconds,
            ) as response:

                item["status_code"] = (
                    response.getcode()
                )

                item["status"] = (
                    "PASS"
                    if response.status
                    in {
                        200,
                        201,
                        204,
                        401,
                        403,
                    }
                    else "FAILED"
                )

        except HTTPError as exc:

            item["status_code"] = (
                exc.code
            )

            item["status"] = (
                "PASS"
                if exc.code
                in {
                    200,
                    201,
                    204,
                    401,
                    403,
                }
                else "FAILED"
            )

            item["error"] = str(
                exc
            )

        except Exception as exc:

            item["error"] = str(
                exc
            )

        results.append(
            item
        )

    return results


# =============================================================================
# SHUTDOWN WAIT
# =============================================================================

def _wait_for_shutdown(
    server: uvicorn.Server,
) -> None:

    """
    Block until uvicorn server should exit.

    Only checks server.should_exit to avoid false wakeups from the application's
    lifespan shutdown handlers.
    """

    while not server.should_exit:

        time.sleep(
            0.2
        )


# =============================================================================
# STARTUP REPORT
# =============================================================================

def _write_report(
    path: Path,
    report: dict[str, Any],
) -> None:

    path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    content = [
        "# Enterprise Startup Report",
        "",
        f"- Status: {report['status']}",
        f"- Timestamp: {report['timestamp']}",
        "",
        "## Initialization order",
        "",
    ]

    for item in report.get(
        "initialization_order",
        [],
    ):

        content.append(
            f"- {item}"
        )

    content.extend(
        [
            "",
            "## Startup timings",
            "",
        ]
    )

    for key, value in report.get(
        "timings",
        {},
    ).items():

        content.append(
            f"- {key}: {value}"
        )

    content.extend(
        [
            "",
            "## Registered services",
            "",
        ]
    )

    for item in report.get(
        "registered_services",
        [],
    ):

        content.append(
            f"- {item}"
        )

    content.extend(
        [
            "",
            "## Registered layers",
            "",
        ]
    )

    for item in report.get(
        "registered_layers",
        [],
    ):

        content.append(
            f"- {item}"
        )

    content.extend(
        [
            "",
            "## Scheduler jobs",
            "",
        ]
    )

    for item in report.get(
        "scheduler_jobs",
        [],
    ):

        content.append(
            f"- {item}"
        )

    content.extend(
        [
            "",
            "## Event Bus subscribers",
            "",
        ]
    )

    for item in report.get(
        "event_bus_subscribers",
        [],
    ):

        content.append(
            f"- {item}"
        )

    content.extend(
        [
            "",
            "## Repositories",
            "",
        ]
    )

    for item in report.get(
        "repositories",
        [],
    ):

        content.append(
            f"- {item}"
        )

    content.extend(
        [
            "",
            "## Health status",
            "",
        ]
    )

    content.append(
        json.dumps(
            report.get(
                "health_status",
                {},
            ),
            indent=2,
            default=str,
        )
    )

    content.extend(
        [
            "",
            "## Frontend status",
            "",
        ]
    )

    content.append(
        json.dumps(
            report.get(
                "frontend_status",
                {},
            ),
            indent=2,
            default=str,
        )
    )

    content.extend(
        [
            "",
            "## Route checks",
            "",
        ]
    )

    for route in report.get(
        "route_checks",
        [],
    ):

        content.append(
            f"- {route['path']}: "
            f"{route['status']} "
            f"({route.get('status_code')})"
        )

    content.extend(
        [
            "",
            "## FastAPI routes",
            "",
        ]
    )

    for route in report.get(
        "fastapi_routes",
        [],
    ):

        methods = ", ".join(
            route["methods"]
        )

        content.append(
            f"- {route['path']}: {methods}"
        )

    content.extend(
        [
            "",
            "## WebSocket status",
            "",
        ]
    )

    content.append(
        json.dumps(
            report.get(
                "websocket_status",
                {},
            ),
            indent=2,
            default=str,
        )
    )

    content.extend(
        [
            "",
            "## Warnings",
            "",
        ]
    )

    for warning in report.get(
        "warnings",
        [],
    ):

        content.append(
            f"- {warning}"
        )

    content.extend(
        [
            "",
            "## Errors",
            "",
        ]
    )

    for error in report.get(
        "errors",
        [],
    ):

        content.append(
            f"- {error}"
        )

    path.write_text(
        "\n".join(content) + "\n",
        encoding="utf-8",
    )


# =============================================================================
# SCRIPT ENTRYPOINT
# =============================================================================

if __name__ == "__main__":
    main()