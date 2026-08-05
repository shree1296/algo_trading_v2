"""Small process lifecycle coordinator for backend_v2 runtime services."""

from __future__ import annotations

import logging
import threading
from typing import Any

logger = logging.getLogger(__name__)


class ApplicationLifecycle:
    """Tracks shutdown state and components registered for orderly stop."""

    def __init__(self) -> None:
        self.shutdown_event = threading.Event()
        self._components: list[Any] = []
        self._lock = threading.Lock()

    def prepare_for_startup(self) -> None:
        self.shutdown_event.clear()

    def register(self, component: Any) -> None:
        with self._lock:
            if component not in self._components:
                self._components.append(component)

    def shutdown(self) -> None:
        self.shutdown_event.set()
        with self._lock:
            components = list(self._components)
        for component in reversed(components):
            stop = getattr(component, "stop", None) or getattr(component, "disconnect", None)
            if callable(stop):
                try:
                    stop()
                except Exception:
                    logger.exception(
                        "Error during shutdown of %s",
                        component.__class__.__name__,
                    )


app_lifecycle = ApplicationLifecycle()