"""Minimal dependency injection container for backend_v2."""

import logging
import threading
from typing import Any, Type, TypeVar

logger = logging.getLogger(__name__)

T = TypeVar("T")


class DependencyContainer:
    """Store service instances by name for later resolution.

    Thread‑safe.  Logs duplicate registration attempts.
    """

    _instance: "DependencyContainer | None" = None
    _shared_instances: dict[str, Any] = {}

    def __new__(cls) -> "DependencyContainer":
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self) -> None:
        self._instances = self._shared_instances
        self._lock = threading.RLock()

    def register(self, name: str, instance: Any, overwrite: bool = False) -> None:
        """Register a service instance by name.

        If a service with the same name is already registered and overwrite is False,
        a warning is logged and the registration is ignored.
        """
        with self._lock:
            if not overwrite and name in self._instances:
                logger.warning(
                    "Duplicate registration attempt for service '%s' (overwrite=False).",
                    name,
                )
                return
            self._instances[name] = instance

    def resolve(self, name: str, default: Any = None) -> Any:
        """Resolve a service by name.  Returns default if not found."""
        with self._lock:
            return self._instances.get(name, default)

    def resolve_by_type(self, type_: Type[T], default: Any = None) -> Any:
        """Resolve a service by its type (instanceof check).

        This is a convenience for type‑based lookups.  It returns the first
        instance whose type matches the given type (or a subclass).
        """
        with self._lock:
            for instance in self._instances.values():
                if isinstance(instance, type_):
                    return instance
        return default

    def all(self) -> dict[str, Any]:
        """Return a copy of all registered services."""
        with self._lock:
            return dict(self._instances)

    def clear(self) -> None:
        """Clear all registered instances from the shared dependency container."""
        with self._lock:
            self._instances.clear()

    def has(self, name: str) -> bool:
        """Check if a service is registered by name."""
        with self._lock:
            return name in self._instances