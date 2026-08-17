"""Runtime Validator — validates every production layer's runtime status.

Observes the existing runtime state via ServiceRegistry, DependencyContainer,
EventBus subscriber introspection, and runtime_observability helpers.

Does NOT modify any production logic, services, or EventBus.
"""

from __future__ import annotations

import logging
import time
from datetime import datetime, timezone
from typing import Any

from backend_v2.core.event_bus import event_bus
from backend_v2.core.registry import ServiceRegistry
from backend_v2.core.dependency_container import DependencyContainer
from backend_v2.core.runtime_observability import (
    service_registry_snapshot,
    event_bus_snapshot,
    _bool_attr,
    _value_attr,
    _safe_call,
    _timestamp_from_epoch,
    _infer_uptime,
)

from .validation_models import (
    LayerValidationResult,
    ValidationStatus,
    RuntimeContext,
    LAYER_DEFINITIONS,
)

logger = logging.getLogger(__name__)


class RuntimeValidator:
    """Validates runtime status of every production layer.

    For each layer, captures:
      - service owner / class name
      - initialized status
      - running status
      - event subscriptions (from EventBus)
      - event publishers (from layer definitions)
      - heartbeat / health check
      - runtime status
      - input timestamp, output timestamp, latency
      - trace id, event id
      - payload summary

    Supports two modes:
      - LIVE: uses RuntimeContext with live ServiceRegistry/DependencyContainer/EventBus
      - OFFLINE: creates new singleton instances (empty when run standalone)
    """

    def __init__(self, runtime_context: RuntimeContext | None = None) -> None:
        self._runtime_context = runtime_context
        self._registry: ServiceRegistry | None = None
        self._container: DependencyContainer | None = None
        if runtime_context and runtime_context.is_live:
            self._registry = runtime_context.service_registry
            self._container = runtime_context.dependency_container

    def _resolve_registries(self) -> None:
        """Resolve the singleton ServiceRegistry and DependencyContainer."""
        if self._runtime_context and self._runtime_context.is_live:
            # Use live references from the running application
            self._registry = self._runtime_context.service_registry
            self._container = self._runtime_context.dependency_container
            return
        if self._registry is None:
            try:
                self._registry = ServiceRegistry()
            except Exception:
                logger.warning("Could not resolve ServiceRegistry")
        if self._container is None:
            try:
                self._container = DependencyContainer()
            except Exception:
                logger.warning("Could not resolve DependencyContainer")

    def _get_service(self, service_key: str) -> Any | None:
        """Get a service by key from registry or container."""
        self._resolve_registries()
        service = None
        if self._registry is not None:
            try:
                service = self._registry.get(service_key)
            except Exception:
                logger.exception("P3-1: suppressed exception in runtime_validator.py:92 function=<module>")
        if service is None and self._container is not None:
            try:
                service = self._container.resolve(service_key)
            except Exception:
                logger.exception("P3-1: suppressed exception in runtime_validator.py:97 function=<module>")
        return service

    def _get_eventbus_subscribers(self) -> dict[str, list[Any]]:
        """Get current EventBus subscriber map."""
        bus = self._runtime_context.event_bus if self._runtime_context and self._runtime_context.is_live else event_bus
        subscribers = getattr(bus, "subscribers", {})
        if callable(subscribers):
            try:
                subscribers = subscribers()
            except Exception:
                return {}
        return dict(subscribers) if subscribers else {}

    def _infer_layer_subscribers(
        self, service: Any, subscribers: dict[str, list[Any]]
    ) -> list[str]:
        """Infer which events a service is subscribed to by matching callbacks."""
        if service is None:
            return []
        service_id = id(service)
        subscribed_events: list[str] = []
        for event_type, callbacks in subscribers.items():
            for cb in callbacks:
                cb_self = None
                try:
                    # Check if callback is a bound method (has __self__)
                    cb_self = getattr(cb, "__self__", None)
                    if cb_self is not None and id(cb_self) == service_id:
                        subscribed_events.append(event_type)
                        break
                    # Check closure-scoped self references
                    if hasattr(cb, "__closure__") and cb.__closure__:
                        for cell in cb.__closure__:
                            try:
                                cell_val = cell.cell_contents
                                if hasattr(cell_val, "__self__"):
                                    inner_self = cell_val.__self__
                                    if inner_self is not None and id(inner_self) == service_id:
                                        subscribed_events.append(event_type)
                                        break
                                elif cell_val is not None and id(cell_val) == service_id:
                                    subscribed_events.append(event_type)
                                    break
                            except (ValueError, AttributeError):
                                pass
                except Exception:
                    logger.exception("P3-1: suppressed exception in runtime_validator.py:144 function=<module>")
        return subscribed_events

    def validate_layer(self, layer_def: dict[str, Any]) -> LayerValidationResult:
        """Validate a single production layer.

        Args:
            layer_def: Layer definition from LAYER_DEFINITIONS.

        Returns:
            LayerValidationResult with all captured fields.
        """
        layer_name = layer_def["name"]
        layer_number = layer_def["number"]
        service_key = layer_def.get("service_key", "")

        result = LayerValidationResult(
            layer_name=layer_name,
            layer_number=layer_number,
            service_owner=None,
            initialized=None,
            running=None,
        )

        service = self._get_service(service_key)

        if service is None:
            result.status = ValidationStatus.MISSING
            result.errors.append(f"Service '{service_key}' not found in registry or container")
            return result

        # Service owner / class name
        result.service_owner = service.__class__.__name__

        # Initialized status
        result.initialized = _bool_attr(
            service, "_initialized", "initialized", "is_initialized", "_started"
        )

        # Running status
        result.running = _bool_attr(
            service, "_running", "running", "is_running", "started"
        )

        # Heartbeat / health check
        health = _safe_call(service, "health_check", "get_health", "health", "get_status")
        if health is not None:
            if isinstance(health, dict):
                result.heartbeat = health.get("status") in ("HEALTHY", "READY", "RUNNING", "OK")
                result.runtime_status = str(health.get("status", "UNKNOWN"))
            else:
                result.heartbeat = True
                result.runtime_status = str(health)
        else:
            result.heartbeat = result.running
            result.runtime_status = "RUNNING" if result.running else (
                "INITIALIZED" if result.initialized else "UNKNOWN"
            )

        # Event subscriptions (from EventBus introspection)
        subscribers = self._get_eventbus_subscribers()
        result.event_subscriptions = self._infer_layer_subscribers(service, subscribers)

        # If no subscribers inferred, fall back to expected subscriptions from definitions
        if not result.event_subscriptions:
            result.event_subscriptions = list(layer_def.get("events_subscribed", []))

        # Expected event publishers (from definitions)
        result.event_publishers = list(layer_def.get("events_published", []))

        # Input timestamp (last activity / event time)
        last_activity = _value_attr(
            service,
            "last_activity", "last_activity_time", "last_tick_time",
            "last_event_time", "_last_event_time", "last_execution_time",
            "_last_timestamp", "last_timestamp",
        )
        result.input_timestamp = _timestamp_from_epoch(last_activity)

        # Output timestamp (last published time)
        output_time = _value_attr(
            service, "_last_published_timestamp", "last_published_timestamp",
        )
        if output_time is None:
            output_time = last_activity
        result.output_timestamp = _timestamp_from_epoch(output_time)

        # Latency (if available)
        latency = _value_attr(
            service, "_latency_ms", "latency_ms", "latency",
        )
        if latency is not None:
            try:
                result.latency_ms = round(float(latency), 2)
            except (TypeError, ValueError):
                pass

        # Trace ID
        result.trace_id = _value_attr(
            service, "_trace_id", "trace_id", "last_trace_id",
        )

        # Event ID
        result.event_id = _value_attr(
            service, "_last_event_id", "last_event_id", "event_id",
        )

        # Payload summary (last known payload summary)
        last_payload = _value_attr(
            service, "_last_payload", "last_payload", "payload",
            "_last_event", "last_event",
        )
        if last_payload is not None and isinstance(last_payload, dict):
            result.payload_summary = {
                k: str(v)[:80] if not isinstance(v, (str, int, float, bool, type(None))) else v
                for k, v in list(last_payload.items())[:10]
            }

        # Determine overall status
        if result.initialized is False:
            result.status = ValidationStatus.FAIL
            result.errors.append("Service is not initialized")
        elif result.running is False:
            result.status = ValidationStatus.WARNING
            result.warnings.append("Service is not running")
        elif result.heartbeat is False:
            result.status = ValidationStatus.WARNING
            result.warnings.append("Service health check failed")
        else:
            result.status = ValidationStatus.PASS

        return result

    def validate_all(self) -> list[LayerValidationResult]:
        """Validate all defined production layers.

        Returns:
            List of LayerValidationResult for each layer.
        """
        results: list[LayerValidationResult] = []
        for layer_def in LAYER_DEFINITIONS:
            try:
                result = self.validate_layer(layer_def)
                results.append(result)
                logger.info(
                    "Layer %s (%s): %s",
                    layer_def["number"],
                    layer_def["name"],
                    result.status.value,
                )
            except Exception as exc:
                logger.exception(
                    "Failed to validate layer %s (%s): %s",
                    layer_def["number"],
                    layer_def["name"],
                    exc,
                )
                results.append(LayerValidationResult(
                    layer_name=layer_def["name"],
                    layer_number=layer_def["number"],
                    service_owner=None,
                    initialized=None,
                    running=None,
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
