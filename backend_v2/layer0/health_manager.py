"""Health aggregation for Layer 0 infrastructure checks."""

from typing import Any

from backend_v2.core.constants import LayerStatus, SYSTEM_STATUS_DEGRADED, SYSTEM_STATUS_FAIL, SYSTEM_STATUS_HEALTHY


class HealthManager:
    """Aggregate component health into a single system view."""

    def __init__(self) -> None:
        self.components: dict[str, dict[str, Any]] = {}

    def update_component(self, name: str, result: dict[str, Any]) -> dict[str, Any]:
        self.components[name] = result
        return result

    def get_status(self) -> dict[str, Any]:
        components = self._visible_components()
        return {
            "status": self._derive_system_status(components),
            "components": components,
        }

    def health_check(self) -> dict[str, Any]:
        return self.get_status()

    def _visible_components(self) -> dict[str, dict[str, Any]]:
        components = dict(self.components)
        ready_layers = {
            name
            for name, result in components.items()
            if name.startswith("layer")
            and isinstance(result, dict)
            and str(result.get("status", "")).upper() in {"READY", "RUNNING", SYSTEM_STATUS_HEALTHY}
        }
        for name, result in list(components.items()):
            if not name.startswith("Layer") or not isinstance(result, dict):
                continue
            status = str(result.get("status", "")).upper()
            if status != "NOT_STARTED":
                continue
            layer_number = ""
            for char in name[len("Layer"):]:
                if not char.isdigit():
                    break
                layer_number += char
            if layer_number and f"layer{layer_number}" in ready_layers:
                components.pop(name, None)
        return components

    def _derive_system_status(self, components: dict[str, dict[str, Any]] | None = None) -> str:
        components = components or self.components
        if not components:
            return SYSTEM_STATUS_FAIL
        statuses = [self._normalize_status(component) for component in components.values()]
        if any(status == SYSTEM_STATUS_FAIL for status in statuses):
            return SYSTEM_STATUS_FAIL
        if any(status == SYSTEM_STATUS_DEGRADED for status in statuses):
            return SYSTEM_STATUS_DEGRADED
        if any(status == "RUNNING" for status in statuses):
            return "RUNNING"
        if any(status == "READY" for status in statuses):
            return "READY"
        if any(status == "NOT_STARTED" for status in statuses):
            return "NOT_STARTED"
        return SYSTEM_STATUS_HEALTHY

    @staticmethod
    def _normalize_status(result: dict[str, Any]) -> str:
        if not isinstance(result, dict):
            return SYSTEM_STATUS_FAIL
        status = str(result.get("status", LayerStatus.FAIL.value)).upper()
        if status in {"NOT_STARTED"}:
            return "NOT_STARTED"
        if status in {LayerStatus.READY.value, SYSTEM_STATUS_HEALTHY, "RUNNING"}:
            return "READY" if status == LayerStatus.READY.value else "RUNNING" if status == "RUNNING" else SYSTEM_STATUS_HEALTHY
        if status == LayerStatus.DEGRADED.value:
            return SYSTEM_STATUS_DEGRADED
        return SYSTEM_STATUS_FAIL
