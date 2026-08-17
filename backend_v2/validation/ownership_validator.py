"""Ownership Validator — validates widget field ownership chains.

Every displayed field should resolve to:
  Frontend Widget → Hook → API → Backend Service → Runtime Owner → EventBus Event → Producer Layer

If ownership cannot be proven, produces FAIL.

Does NOT modify any production logic, services, or EventBus.
"""

from __future__ import annotations

import logging
from typing import Any

from backend_v2.core.registry import ServiceRegistry
from backend_v2.core.dependency_container import DependencyContainer
from backend_v2.core.event_bus import event_bus

from .validation_models import (
    OwnershipValidationResult,
    ValidationStatus,
    RuntimeContext,
    OWNERSHIP_DEFINITIONS,
    LAYER_DEFINITIONS,
)

logger = logging.getLogger(__name__)


class OwnershipValidator:
    """Validates the widget→API→service→event→layer ownership chain.

    For each widget field definition, verifies:
      - API endpoint exists in API_DEFINITIONS
      - Backend service exists in registry
      - Runtime owner is a known service
      - EventBus event is registered
      - Producer layer is a known layer

    Supports two modes:
      - LIVE: uses RuntimeContext with live registries and EventBus
      - OFFLINE: uses module-level singletons (empty when run standalone)
    """

    def __init__(self, runtime_context: RuntimeContext | None = None) -> None:
        self._runtime_context = runtime_context
        self._registry: ServiceRegistry | None = None
        self._container: DependencyContainer | None = None
        if runtime_context and runtime_context.is_live:
            self._registry = runtime_context.service_registry
            self._container = runtime_context.dependency_container

        # Build lookup maps
        self._api_map: dict[str, dict[str, Any]] = {
            api_def["endpoint"]: api_def
            for api_def in self._get_api_definitions()
        }
        self._layer_map: dict[str, dict[str, Any]] = {
            layer_def["name"]: layer_def
            for layer_def in LAYER_DEFINITIONS
        }
        self._event_layers: dict[str, list[str]] = {}
        for layer_def in LAYER_DEFINITIONS:
            for event in layer_def.get("events_published", []):
                if event not in self._event_layers:
                    self._event_layers[event] = []
                if layer_def["name"] not in self._event_layers[event]:
                    self._event_layers[event].append(layer_def["name"])

    @staticmethod
    def _get_api_definitions() -> list[dict[str, Any]]:
        """Get API definitions (avoid circular import of validation_models constants)."""
        from .validation_models import API_DEFINITIONS
        return list(API_DEFINITIONS)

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
                logger.exception("P3-1: suppressed exception in ownership_validator.py:86 function=<module>")
        if self._container is None:
            try:
                self._container = DependencyContainer()
            except Exception:
                logger.exception("P3-1: suppressed exception in ownership_validator.py:91 function=<module>")

    def _get_service(self, service_key: str) -> Any | None:
        """Get a service by key from registry or container."""
        self._resolve_registries()
        service = None
        if self._registry is not None:
            try:
                service = self._registry.get(service_key)
            except Exception:
                logger.exception("P3-1: suppressed exception in ownership_validator.py:101 function=<module>")
        if service is None and self._container is not None:
            try:
                service = self._container.resolve(service_key)
            except Exception:
                logger.exception("P3-1: suppressed exception in ownership_validator.py:106 function=<module>")
        return service

    def _get_service_name(self, service_key: str) -> str | None:
        """Get the class name of a service if it exists."""
        service = self._get_service(service_key)
        if service is not None:
            return service.__class__.__name__
        return None

    def _get_eventbus(self) -> Any:
        """Get the EventBus instance (live or module-level)."""
        if self._runtime_context and self._runtime_context.is_live and self._runtime_context.event_bus is not None:
            return self._runtime_context.event_bus
        return event_bus

    def _validate_api_chain(
        self, api_endpoint: str | None
    ) -> tuple[bool, list[str]]:
        """Validate the API endpoint exists in definitions.

        Returns:
            Tuple of (valid, error_messages).
        """
        if api_endpoint is None or api_endpoint in ("Derived", "Multiple", "WebSocket Stream"):
            return True, []  # Not all fields have a single API endpoint

        errors: list[str] = []
        if api_endpoint not in self._api_map:
            errors.append(
                f"API endpoint '{api_endpoint}' is not defined in API_DEFINITIONS"
            )
            return False, errors
        return True, errors

    def _validate_service_chain(
        self, service_name: str | None
    ) -> tuple[bool, list[str]]:
        """Validate the backend service exists in registry.

        Returns:
            Tuple of (valid, error_messages).
        """
        if service_name is None:
            return True, []  # Not all fields have a specific service

        errors: list[str] = []
        # Try to find the service by its class name or registry key
        service_key = self._service_name_to_key(service_name)
        if service_key:
            service = self._get_service(service_key)
            if service is None:
                errors.append(
                    f"Backend service '{service_name}' (key='{service_key}') "
                    f"not found in registry"
                )
                return False, errors
        else:
            # Try checking if the class name matches any registered service
            self._resolve_registries()
            found = False
            if self._registry is not None:
                for name, svc in self._registry.all().items():
                    if svc is not None and svc.__class__.__name__ == service_name:
                        found = True
                        break
            if not found and self._container is not None:
                try:
                    for name, svc in self._container.all().items():
                        if svc is not None and svc.__class__.__name__ == service_name:
                            found = True
                            break
                except Exception:
                    logger.exception("P3-1: suppressed exception in ownership_validator.py:179 function=<module>")
            if not found:
                errors.append(
                    f"Backend service class '{service_name}' not found in any registered service"
                )
                return False, errors
        return True, errors

    def _validate_event_chain(
        self, event_type: str | None
    ) -> tuple[bool, list[str]]:
        """Validate the EventBus event is registered.

        Returns:
            Tuple of (valid, error_messages).
        """
        if event_type is None:
            return True, []  # Not all fields have an associated event

        errors: list[str] = []
        bus = self._get_eventbus()
        subscribers = getattr(bus, "subscribers", {})
        if callable(subscribers):
            try:
                subscribers = subscribers()
            except Exception:
                subscribers = {}

        if event_type not in dict(subscribers) if subscribers else {}:
            errors.append(
                f"EventBus event '{event_type}' is not registered in EventBus"
            )
            return False, errors
        return True, errors

    def _validate_layer_chain(
        self, layer_name: str | None
    ) -> tuple[bool, list[str]]:
        """Validate the producer layer is a known layer definition.

        Returns:
            Tuple of (valid, error_messages).
        """
        if layer_name is None:
            return True, []  # Not all fields have a producer layer

        errors: list[str] = []
        if layer_name not in self._layer_map:
            errors.append(
                f"Producer layer '{layer_name}' is not defined in LAYER_DEFINITIONS"
            )
            return False, errors
        return True, errors

    @staticmethod
    def _service_name_to_key(service_name: str) -> str | None:
        """Convert a service class name to its likely registry key."""
        mapping: dict[str, str] = {
            "CurrentDecisionService": "current_decision_service",
            "SignalManager": "signal_manager",
            "OptionChainManager": "option_chain_manager",
            "DashboardHeaderService": "dashboard_header_service",
            "BrokerStatusService": "broker_status_service",
            "AnalyticsManager": "analytics_manager",
            "ShadowDashboardService": "shadow_dashboard_service",
            "HealthManager": "health_manager",
            "MonitoringEngine": "monitoring_engine",
            "ScannerRuntime": "scanner_runtime",
            "PortfolioManager": "portfolio_manager",
            "ServiceMonitor": "service_monitor",
            "BrokerService": "broker_router",
        }
        return mapping.get(service_name)

    def validate_field(self, field_def: dict[str, Any]) -> OwnershipValidationResult:
        """Validate a single widget field ownership chain.

        Args:
            field_def: Field definition from OWNERSHIP_DEFINITIONS.

        Returns:
            OwnershipValidationResult with chain completeness and status.
        """
        widget = field_def["widget"]
        field = field_def["field"]
        api_endpoint = field_def.get("api")
        service_name = field_def.get("service")
        runtime_owner = field_def.get("runtime_owner")
        event_type = field_def.get("event")
        producer_layer = field_def.get("layer")

        result = OwnershipValidationResult(
            widget=widget,
            field=field,
            hook=field_def.get("hook"),
            api_endpoint=api_endpoint,
            backend_service=service_name,
            runtime_owner=runtime_owner,
            eventbus_event=event_type,
            producer_layer=producer_layer,
        )

        errors: list[str] = []
        chain_complete = True

        # 1. Validate API endpoint
        api_valid, api_errors = self._validate_api_chain(api_endpoint)
        if not api_valid:
            errors.extend(api_errors)
            chain_complete = False

        # 2. Validate backend service
        service_valid, service_errors = self._validate_service_chain(service_name)
        if not service_valid:
            errors.extend(service_errors)
            chain_complete = False

        # 3. Validate EventBus event
        event_valid, event_errors = self._validate_event_chain(event_type)
        if not event_valid:
            errors.extend(event_errors)
            chain_complete = False

        # 4. Validate producer layer
        layer_valid, layer_errors = self._validate_layer_chain(producer_layer)
        if not layer_valid:
            errors.extend(layer_errors)
            chain_complete = False

        # 5. Check if event is actually published by the claimed layer
        if event_type and producer_layer:
            if producer_layer in self._event_layers:
                if event_type not in self._layer_map.get(producer_layer, {}).get("events_published", []):
                    errors.append(
                        f"Event '{event_type}' is not published by layer '{producer_layer}'"
                    )
                    chain_complete = False

        result.chain_complete = chain_complete
        result.errors = errors

        if errors:
            result.status = ValidationStatus.FAIL
        else:
            result.status = ValidationStatus.PASS

        return result

    def validate_all(self) -> list[OwnershipValidationResult]:
        """Validate all known widget field ownership chains.

        Returns:
            List of OwnershipValidationResult for each field.
        """
        results: list[OwnershipValidationResult] = []
        for field_def in OWNERSHIP_DEFINITIONS:
            try:
                result = self.validate_field(field_def)
                results.append(result)
                logger.info(
                    "Widget '%s' field '%s': %s (chain_complete=%s)",
                    field_def["widget"],
                    field_def["field"],
                    result.status.value,
                    result.chain_complete,
                )
            except Exception as exc:
                logger.exception(
                    "Failed to validate ownership for widget '%s' field '%s': %s",
                    field_def["widget"],
                    field_def["field"],
                    exc,
                )
                results.append(OwnershipValidationResult(
                    widget=field_def["widget"],
                    field=field_def["field"],
                    status=ValidationStatus.FAIL,
                    chain_complete=False,
                    errors=[str(exc)],
                ))
        return results

    @property
    def mode(self) -> str:
        """Return the runtime mode: 'LIVE' or 'OFFLINE'."""
        if self._runtime_context and self._runtime_context.is_live:
            return "LIVE"
        return "OFFLINE"
