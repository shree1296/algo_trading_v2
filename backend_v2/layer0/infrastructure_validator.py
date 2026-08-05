"""Orchestrator for Layer 0 infrastructure checks."""

from typing import Any

from backend_v2.core.constants import LayerStatus, STARTUP_ALLOWED_SYSTEM_STATUSES
from backend_v2.core.logger import get_logger
from .broker_validator import BrokerValidator
from .configuration_validator import ConfigurationValidator
from .database_monitor import DatabaseMonitor
from .health_manager import HealthManager
from .startup_validator import StartupValidator

logger = get_logger(__name__)


class InfrastructureValidator:
    """Run all Layer 0 infrastructure checks and aggregate their results."""

    def __init__(self) -> None:
        self.startup_validator = StartupValidator()
        self.configuration_validator = ConfigurationValidator()
        self.broker_validator = BrokerValidator()
        self.database_monitor = DatabaseMonitor()
        self.health_manager = HealthManager()

    def check(self) -> dict[str, Any]:
        components = {
            "startup": self.startup_validator.check(),
            "configuration": self.configuration_validator.check(),
            "broker": self.broker_validator.check(),
            "database": self.database_monitor.check_health(),
        }
        for name, result in components.items():
            self.health_manager.update_component(name, result)

        system_status = self._derive_system_status(components)
        return {
            "service": "layer0",
            "system_status": system_status,
            "startup_output": self.resolve_startup_output(system_status),
            "components": components,
            "timestamp": self._timestamp(),
        }

    def health_check(self) -> dict[str, Any]:
        return self.health_manager.get_status()

    @staticmethod
    def resolve_startup_output(system_status: str) -> str:
        return "STARTUP_READY" if str(system_status).upper() in STARTUP_ALLOWED_SYSTEM_STATUSES else "STARTUP_BLOCKED"

    @staticmethod
    def _derive_system_status(components: dict[str, dict[str, Any]]) -> str:
        statuses = [str(component.get("status", LayerStatus.FAIL.value)).upper() for component in components.values()]
        if any(status == LayerStatus.FAIL.value for status in statuses):
            return "FAIL"
        if any(status == LayerStatus.DEGRADED.value for status in statuses):
            return "DEGRADED"
        return "HEALTHY"

    @staticmethod
    def _timestamp() -> str:
        from datetime import datetime

        return datetime.utcnow().isoformat()
