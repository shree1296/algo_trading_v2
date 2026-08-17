"""API Validator — inspects every cockpit API endpoint.

Validates:
  - Backend owner
  - Expected service
  - Expected EventBus event
  - Realtime / Polling / WebSocket mode
  - Response schema
  - Latency
  - Missing fields
  - Derived fields
  - Hardcoded values

Does NOT modify any production logic, services, or EventBus.
"""

from __future__ import annotations

import logging
import time
from typing import Any

from backend_v2.core.registry import ServiceRegistry
from backend_v2.core.dependency_container import DependencyContainer
from backend_v2.core.event_bus import event_bus

from .validation_models import (
    ApiValidationResult,
    ValidationStatus,
    RuntimeContext,
    API_DEFINITIONS,
)

logger = logging.getLogger(__name__)


class ApiValidator:
    """Validates API endpoints against the canonical API_DEFINITIONS.

    For each API endpoint, checks:
      - Backend owner service exists in registry
      - Expected EventBus event is known
      - Mode (realtime/polling/websocket) matches definition
      - Response schema validity (if endpoint is reachable)
      - Latency measurement
      - Missing / derived / hardcoded field detection

    Supports two modes:
      - LIVE: uses RuntimeContext with live registries, EventBus, and FastAPI TestClient
      - OFFLINE: uses module-level singletons and static definitions only
    """

    def __init__(self, runtime_context: RuntimeContext | None = None) -> None:
        self._runtime_context = runtime_context
        self._base_url = "http://localhost:8000"
        self._registry: ServiceRegistry | None = None
        self._container: DependencyContainer | None = None
        if runtime_context and runtime_context.is_live:
            self._registry = runtime_context.service_registry
            self._container = runtime_context.dependency_container

    def _resolve_registries(self) -> None:
        """Resolve the singleton ServiceRegistry and DependencyContainer."""
        if self._runtime_context and self._runtime_context.is_live:
            self._registry = self._runtime_context.service_registry
            self._container = self._runtime_context.dependency_container
            return
        if self._registry is None:
            try:
                self._registry = ServiceRegistry()
            except Exception:
                logger.exception("P3-1: suppressed exception in api_validator.py:71 function=<module>")
        if self._container is None:
            try:
                self._container = DependencyContainer()
            except Exception:
                logger.exception("P3-1: suppressed exception in api_validator.py:76 function=<module>")

    def _get_service(self, service_key: str) -> Any | None:
        """Get a service by key from registry or container."""
        self._resolve_registries()
        service = None
        if self._registry is not None:
            try:
                service = self._registry.get(service_key)
            except Exception:
                logger.exception("P3-1: suppressed exception in api_validator.py:86 function=<module>")
        if service is None and self._container is not None:
            try:
                service = self._container.resolve(service_key)
            except Exception:
                logger.exception("P3-1: suppressed exception in api_validator.py:91 function=<module>")
        return service

    def _check_service_exists(self, service_key: str) -> bool:
        """Check if a service exists in registry or container."""
        return self._get_service(service_key) is not None

    def _get_eventbus(self) -> Any:
        """Get the EventBus instance (live or module-level)."""
        if self._runtime_context and self._runtime_context.is_live and self._runtime_context.event_bus is not None:
            return self._runtime_context.event_bus
        return event_bus

    def _check_eventbus_event(self, event_type: str | None) -> bool:
        """Check if an EventBus event type is known."""
        if event_type is None:
            return True  # Not all APIs have an associated event
        bus = self._get_eventbus()
        subscribers = getattr(bus, "subscribers", {})
        if callable(subscribers):
            try:
                subscribers = subscribers()
            except Exception:
                return False
        return event_type in dict(subscribers) if subscribers else False

    def _make_real_api_call(self, api_def: dict[str, Any]) -> dict[str, Any] | None:
        """Make a real HTTP call to the API endpoint using FastAPI TestClient.

        Only works in LIVE mode when fastapi_app is available in RuntimeContext.
        Returns a dict with status_code, latency_ms, data, and ok — or None.
        """
        if not self._runtime_context or not self._runtime_context.is_live:
            return None
        app = self._runtime_context.fastapi_app
        if app is None:
            return None
        method = api_def.get("method", "GET").lower()
        if method not in ("get", "post"):
            return None  # Skip WebSocket / unsupported methods
        endpoint = api_def.get("endpoint", "")
        t0 = time.perf_counter()
        try:
            from fastapi.testclient import TestClient
            # raise_server_exceptions=False converts unhandled handler errors
            # into 500 responses for read-only validation instead of raising.
            client = TestClient(app, raise_server_exceptions=False)
            if method == "get":
                response = client.get(endpoint, timeout=10)
            else:
                response = client.post(endpoint, timeout=10)
            latency_ms = round((time.perf_counter() - t0) * 1000, 2)
            data = None
            try:
                data = response.json()
            except Exception:
                data = None
            return {
                "status_code": int(response.status_code),
                "latency_ms": latency_ms,
                "data": data,
                "ok": 200 <= int(response.status_code) < 400,
            }
        except Exception as exc:
            logger.debug("Could not make real API call to %s: %s", endpoint, exc)
            return None

    def _check_expected_fields(self, api_def: dict[str, Any], live_call: dict[str, Any] | None = None) -> list[str]:
        """Check for expected response fields based on endpoint type.

        Returns list of missing fields.
        """
        endpoint = api_def["endpoint"]
        missing: list[str] = []

        # Define expected fields per endpoint
        expected_fields_map: dict[str, list[str]] = {
            "/api/v1/scanner/current-decision": [
                "status", "state", "symbol", "action", "probability",
                "confidence", "risk", "pipeline", "lastUpdated",
            ],
            "/api/v1/signals/live": ["signals"],
            "/api/v1/option-chain/analytics": ["nifty", "banknifty"],
            "/api/v1/dashboard/header": [
                "marketStatus", "nifty", "bankNifty", "capital",
                "dailyPnL", "data_status", "pipeline",
            ],
            "/api/v1/broker/connection-status": [
                "isConnected", "pendingOrders", "openPositions", "status",
            ],
            "/api/v1/dashboard/analytics": [
                "netPnL", "winRate", "avgWin", "avgLoss",
            ],
            "/api/v1/shadow/dashboard": [],
            "/api/v1/system/health": ["status"],
            "/api/v1/monitoring/health": ["status"],
        }

        # Try to get actual response from the service (or via real API call)
        data = None
        if live_call is not None and isinstance(live_call, dict):
            data = live_call.get("data")
        elif self._runtime_context and self._runtime_context.is_live:
            call_result = self._make_real_api_call(api_def)
            if call_result is not None:
                data = call_result.get("data")

        if data is not None and isinstance(data, dict):
            # Check live response against expected fields
            expected = expected_fields_map.get(endpoint, [])
            for field in expected:
                if field not in data:
                    missing.append(field)
            return missing

        # Fallback: try to get response from the service directly
        service_key = api_def.get("expected_service", "")
        service = self._get_service(service_key) if service_key else None

        if service is not None:
            try:
                if endpoint == "/api/v1/scanner/current-decision":
                    data = getattr(service, "get_current", lambda: {})()
                    if isinstance(data, dict):
                        expected = expected_fields_map.get(endpoint, [])
                        for field in expected:
                            if field not in data:
                                missing.append(field)
            except Exception:
                logger.exception("P3-1: suppressed exception in api_validator.py:220 function=<module>")

        return missing

    def _detect_hardcoded_values(self, api_def: dict[str, Any]) -> list[str]:
        """Detect potentially hardcoded values in API responses.

        This is a static analysis based on the known API implementation.
        """
        endpoint = api_def["endpoint"]

        # Known hardcoded values from the codebase analysis
        endpoint_hardcoded_map: dict[str, list[str]] = {
            "/api/v1/scanner/current-decision": [
                "MARKET CLOSED badge text",
                "WAITING_FOR_MARKET state text",
            ],
            "/api/v1/dashboard/header": [
                "data_status defaults",
            ],
            "/api/v1/option-chain/analytics": [
                "NEUTRAL sentiment fallback",
                "STABLE regime fallback",
            ],
        }

        return endpoint_hardcoded_map.get(endpoint, [])

    def _detect_derived_fields(self, api_def: dict[str, Any]) -> list[str]:
        """Detect fields that are derived/computed rather than directly observed."""
        endpoint = api_def["endpoint"]

        # Known derived fields from the codebase analysis
        endpoint_derived_map: dict[str, list[str]] = {
            "/api/v1/scanner/current-decision": [
                "pipeline",  # Built from state machine, not directly observed
                "status",    # Derived from state machine
                "decisionAgeMs",  # Computed from last_updated
                "stateAgeMs",     # Computed from state_changed_at
            ],
            "/api/v1/dashboard/header": [
                "pipeline",      # Computed latency breakdown
                "data_status",   # Derived from multiple sources
            ],
            "/api/v1/dashboard/analytics": [
                "riskReward",  # Derived from avgWin / avgLoss
            ],
        }

        return endpoint_derived_map.get(endpoint, [])

    def validate_api(self, api_def: dict[str, Any]) -> ApiValidationResult:
        """Validate a single API endpoint.

        Args:
            api_def: API definition from API_DEFINITIONS.

        Returns:
            ApiValidationResult with status and diagnostics.
        """
        endpoint = api_def["endpoint"]
        method = api_def["method"]
        service_key = api_def.get("expected_service", "")
        expected_event = api_def.get("expected_eventbus_event")

        result = ApiValidationResult(
            endpoint=endpoint,
            method=method,
            backend_owner=api_def.get("backend_owner"),
            expected_service=service_key,
            expected_eventbus_event=expected_event,
            realtime=api_def.get("realtime"),
            polling=api_def.get("polling"),
            websocket=api_def.get("websocket"),
        )

        live_call = None
        # 0b. Real HTTP validation against the live app (LIVE mode only).
        #     Captures HTTP status, latency, and schema validity from the
        #     actually-mounted route rather than static inspection.
        can_http = api_def.get("method", "GET").upper() in ("GET", "POST")
        if self._runtime_context and self._runtime_context.is_live and can_http:
            live_call = self._make_real_api_call(api_def)
            if live_call is not None:
                result.http_status = live_call.get("status_code")
                if live_call.get("latency_ms") is not None:
                    result.latency_ms = round(float(live_call["latency_ms"]), 2)
                if live_call.get("ok"):
                    result.response_schema_valid = True
                else:
                    status_code = live_call.get("status_code")
                    if status_code is not None and int(status_code) >= 500:
                        result.response_schema_valid = False
                        result.status = ValidationStatus.FAIL
                        result.errors.append(
                            f"Live HTTP {status_code} response from {endpoint}"
                        )
                    else:
                        result.response_schema_valid = False
                        result.warnings.append(
                            f"Non-2xx HTTP {status_code} response from {endpoint}"
                        )

        # 1. Check backend owner service exists
        if service_key:
            service_exists = self._check_service_exists(service_key)
            if not service_exists:
                result.status = ValidationStatus.FAIL
                result.errors.append(
                    f"Backend service '{service_key}' not found in registry"
                )

        # 2. Check expected EventBus event is known
        if expected_event:
            event_known = self._check_eventbus_event(expected_event)
            if not event_known:
                result.status = ValidationStatus.FAIL
                result.errors.append(
                    f"Expected EventBus event '{expected_event}' is not registered"
                )

        # 3. Check for missing fields
        missing_fields = self._check_expected_fields(api_def, live_call=live_call)
        if missing_fields:
            result.missing_fields = missing_fields
            if result.status == ValidationStatus.PASS:
                result.status = ValidationStatus.WARNING
            result.warnings.append(
                f"Missing expected fields: {', '.join(missing_fields)}"
            )

        # 4. Detect hardcoded values
        hardcoded_values = self._detect_hardcoded_values(api_def)
        if hardcoded_values:
            result.hardcoded_values = hardcoded_values
            if result.status == ValidationStatus.PASS:
                result.status = ValidationStatus.WARNING
            result.warnings.append(
                f"Potentially hardcoded values: {', '.join(hardcoded_values)}"
            )

        # 5. Detect derived fields
        derived_fields = self._detect_derived_fields(api_def)
        if derived_fields:
            result.derived_fields = derived_fields
            if result.status == ValidationStatus.PASS:
                result.status = ValidationStatus.WARNING
            result.warnings.append(
                f"Derived/computed fields: {', '.join(derived_fields)}"
            )

        # 6. Measure latency (if we can reach the service).
        #    Prefer the real HTTP latency already captured in LIVE mode.
        service = self._get_service(service_key) if service_key else None
        if service is not None and result.latency_ms is None:
            t0 = time.perf_counter()
            try:
                if endpoint == "/api/v1/scanner/current-decision":
                    getattr(service, "get_current", lambda: {})()
                elif endpoint == "/api/v1/signals/live":
                    getattr(service, "get_latest", lambda _: None)("NIFTY")
                elif endpoint == "/api/v1/system/health":
                    if hasattr(service, "health_check"):
                        service.health_check()
                result.latency_ms = round((time.perf_counter() - t0) * 1000, 2)
            except Exception:
                result.latency_ms = round((time.perf_counter() - t0) * 1000, 2)

        # Set default status if no issues found
        if result.status == ValidationStatus.PASS and not result.errors:
            result.status = ValidationStatus.PASS

        return result

    def validate_all(self) -> list[ApiValidationResult]:
        """Validate all known API endpoints.

        Returns:
            List of ApiValidationResult for each endpoint.
        """
        results: list[ApiValidationResult] = []
        for api_def in API_DEFINITIONS:
            try:
                result = self.validate_api(api_def)
                results.append(result)
                logger.info(
                    "API %s %s: %s",
                    api_def["method"],
                    api_def["endpoint"],
                    result.status.value,
                )
            except Exception as exc:
                logger.exception(
                    "Failed to validate API %s %s: %s",
                    api_def["method"],
                    api_def["endpoint"],
                    exc,
                )
                results.append(ApiValidationResult(
                    endpoint=api_def["endpoint"],
                    method=api_def["method"],
                    backend_owner=api_def.get("backend_owner"),
                    expected_service=api_def.get("expected_service"),
                    expected_eventbus_event=api_def.get("expected_eventbus_event"),
                    status=ValidationStatus.FAIL,
                    errors=[str(exc)],
                ))
        return results

    @property
    def mode(self) -> str:
        """Return the runtime mode: 'LIVE' or 'OFFLINE'."""
        if self._runtime_context and self._runtime_context.is_live:
            return "LIVE"
        return "OFFLINE"
