"""Simple service registry for backend_v2."""

from typing import Any

from .logger import get_logger


class ServiceRegistry:
    """Register and retrieve singleton-style services."""

    _instance: "ServiceRegistry | None" = None
    _shared_services: dict[str, Any] = {}

    def __new__(cls) -> "ServiceRegistry":
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self) -> None:
        self._services = self._shared_services

    def register(self, name: str, service: Any, overwrite: bool = False) -> None:
        if not overwrite and name in self._services:
            return
        if overwrite and name in self._services:
            logger = get_logger(__name__)
            old = self._services[name]
            logger.info(
                "Replacing service registration: %s old=%s new=%s",
                name,
                hex(id(old)),
                hex(id(service)),
            )
        self._services[name] = service

    def get(self, name: str, default: Any = None) -> Any:
        return self._services.get(name, default)

    def has(self, name: str) -> bool:
        return name in self._services

    def all(self) -> dict[str, Any]:
        return dict(self._services)

    def clear(self) -> None:
        """Clear all registered services from the shared registry."""
        self._services.clear()
