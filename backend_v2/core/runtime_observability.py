"""
Read-only runtime observability helpers.

These helpers inspect already-registered runtime objects. They do not create
services, call trading engines, publish events, or mutate trading state.
"""

from __future__ import annotations

import logging
import time
from datetime import datetime, timezone
from typing import Any

from backend_v2.core.dependency_container import DependencyContainer
from backend_v2.core.event_bus import event_bus
from backend_v2.core.registry import ServiceRegistry


logger = logging.getLogger(__name__)


CORE_SERVICES = [
    "market_feed",
    "scanner_manager",
    "probability_manager",
    "signal_manager",
    "risk_manager",
    "execution_manager",
]


# Dashboard services that may not be in ServiceRegistry but should be included
# in the runtime observability snapshot.
_DASHBOARD_SERVICE_NAMES = [
    "dashboard_header_service",
    "shadow_dashboard_service",
    "market_status_service",
]


SERVICE_DEPENDENCIES: dict[str, list[str]] = {
    "market_feed": [
        "event_bus",
        "market_cache",
    ],
    "subscription_manager": [
        "market_feed",
        "option_chain_service",
    ],
    "scanner_manager": [
        "event_bus",
        "feature_manager",
    ],
    "probability_manager": [
        "event_bus",
        "scanner_manager",
    ],
    "signal_manager": [
        "event_bus",
        "probability_manager",
    ],
    "risk_manager": [
        "event_bus",
        "signal_manager",
    ],
    "execution_manager": [
        "event_bus",
        "risk_manager",
        "broker_router",
    ],
}


def utc_timestamp() -> str:
    """Return the current UTC timestamp in millisecond ISO-8601 format."""
    now = datetime.now(timezone.utc)

    return (
        now.strftime("%Y-%m-%dT%H:%M:%S.")
        + f"{now.microsecond // 1000:03d}Z"
    )


def _safe_call(service: Any, *method_names: str) -> Any:
    """
    Safely call the first available callable method.

    This function is intentionally read-only from the perspective of this
    observability module. It only invokes health/status-style methods supplied
    by the existing service implementation.
    """

    for name in method_names:
        method = getattr(service, name, None)

        if callable(method):
            try:
                return method()

            except Exception as exc:
                return {
                    "status": "ERROR",
                    "error": str(exc),
                }

    return None


def _bool_attr(service: Any, *names: str) -> bool | None:
    """Return the first available boolean-like service attribute."""

    for name in names:
        if not hasattr(service, name):
            continue

        value = getattr(service, name)

        if callable(value):
            try:
                value = value()
            except Exception:
                continue

        return bool(value)

    return None


def _value_attr(service: Any, *names: str) -> Any:
    """Return the first available non-callable service attribute."""

    for name in names:
        if not hasattr(service, name):
            continue

        value = getattr(service, name)

        if callable(value):
            continue

        return value

    return None


def _timestamp_from_epoch(value: Any) -> str | None:
    """Convert an epoch-like value to an ISO timestamp when possible."""

    if value in (None, ""):
        return None

    try:
        return datetime.fromtimestamp(
            float(value),
            timezone.utc,
        ).isoformat()

    except Exception:
        return str(value)


def _health_status(
    health: Any,
    exists: bool,
    running: bool | None,
    initialized: bool | None,
) -> str:
    """Determine a normalized observability health status."""

    if not exists:
        return "MISSING"

    if isinstance(health, dict):
        status = health.get("status") or health.get("health")

        if status:
            return str(status)

    if running is False:
        return "WAITING_FOR_MARKET"

    if initialized is False:
        return "INITIALIZING"

    return "UNKNOWN"


def _infer_uptime(service: Any) -> float | None:
    """Infer service uptime from common startup timestamp attributes."""

    started_at = _value_attr(
        service,
        "started_at",
        "start_time",
        "_start_time",
        "_started_at",
    )

    try:
        if started_at:
            return round(
                time.time() - float(started_at),
                2,
            )

    except Exception:
        return None

    return None


def _try_add_dashboard_services(
    services: dict[str, Any],
) -> None:
    """
    Add known dashboard singleton services when they are not already present.

    These imports are optional and failure to import one must not prevent the
    runtime observability endpoint from functioning.
    """

    for name in _DASHBOARD_SERVICE_NAMES:

        if name in services:
            continue

        try:

            if name == "dashboard_header_service":

                from backend_v2.services.dashboard_header_service import (
                    dashboard_header_service,
                )

                services[name] = dashboard_header_service

            elif name == "shadow_dashboard_service":

                from backend_v2.services.shadow_dashboard_service import (
                    shadow_dashboard_service,
                )

                services[name] = shadow_dashboard_service

            elif name == "market_status_service":

                from backend_v2.layer1_market.market_status_service import (
                    market_status_service,
                )

                services[name] = market_status_service

        except Exception:
            logger.exception(
                "Runtime observability could not import optional "
                "dashboard service: %s",
                name,
            )


def service_registry_snapshot() -> dict[str, Any]:
    """
    Return a read-only snapshot of registered runtime services.

    Existing service instances are inspected only. Missing services are not
    instantiated by this function.
    """

    registry = ServiceRegistry()
    container = DependencyContainer()

    services = dict(registry.all())
    container_services = container.all()

    # Merge container services while preserving already-registered instances.
    for name, service in container_services.items():
        services.setdefault(name, service)

    # Include known dashboard singleton services where available.
    _try_add_dashboard_services(services)

    rows: dict[str, dict[str, Any]] = {}

    for name, service in sorted(services.items()):

        if name.startswith("_"):
            continue

        exists = service is not None

        health = (
            _safe_call(
                service,
                "health_check",
                "get_health",
                "health",
            )
            if exists
            else None
        )

        running = (
            _bool_attr(
                service,
                "is_running",
                "running",
                "_running",
                "started",
                "_started",
            )
            if exists
            else False
        )

        initialized = (
            _bool_attr(
                service,
                "initialized",
                "_initialized",
                "is_initialized",
            )
            if exists
            else False
        )

        last_activity = _value_attr(
            service,
            "last_activity",
            "last_activity_time",
            "last_tick_time",
            "last_event_time",
            "_last_event_time",
            "last_execution_time",
        )

        last_error = _value_attr(
            service,
            "last_error",
            "_last_error",
            "error",
            "_error",
        )

        restart_count = (
            _value_attr(
                service,
                "restart_count",
                "reconnect_count",
                "_restart_count",
            )
            or 0
        )

        rows[name] = {
            "service_name": name,
            "class": (
                service.__class__.__name__
                if exists
                else None
            ),
            "running": running,
            "initialized": initialized,
            "healthy": _health_status(
                health,
                exists,
                running,
                initialized,
            ),
            "health": health,
            "last_activity": _timestamp_from_epoch(
                last_activity
            ),
            "last_error": (
                str(last_error)
                if last_error not in (None, "")
                else None
            ),
            "restart_count": restart_count,
            "dependencies": SERVICE_DEPENDENCIES.get(
                name,
                [],
            ),
            "uptime": (
                _infer_uptime(service)
                if exists
                else None
            ),
            "object_id": (
                id(service)
                if exists
                else None
            ),
        }

    missing_core = [
        name
        for name in CORE_SERVICES
        if name not in rows
    ]

    return {
        "timestamp": utc_timestamp(),
        "registry_object_id": id(registry),
        "container_object_id": id(container),
        "service_count": len(rows),
        "services": rows,
        "missing_core_services": missing_core,
    }


def event_bus_snapshot() -> dict[str, Any]:
    """
    Return a read-only snapshot of the existing global event bus.
    """

    health = event_bus.health_check()

    subscribers = getattr(
        event_bus,
        "subscribers",
        {},
    )

    registered_events = sorted(
        str(name)
        for name in subscribers.keys()
    )

    callback_count = sum(
        len(callbacks)
        for callbacks in subscribers.values()
    )

    return {
        "timestamp": utc_timestamp(),
        "registered_events": registered_events,
        "subscriber_count": callback_count,
        "callback_count": callback_count,
        "queue_size": health.get(
            "queue_size",
            0,
        ),
        "processed_events": health.get(
            "processed_events",
            0,
        ),
        "dropped_events": health.get(
            "dropped_events",
            0,
        ),
        "last_published_event": health.get(
            "last_published_event",
        ),
        "last_published_timestamp": health.get(
            "last_published_timestamp",
        ),
        "health": health,
    }