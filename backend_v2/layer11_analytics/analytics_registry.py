from __future__ import annotations

from typing import Any


class AnalyticsRegistry:
    """Registry for analytics-layer services."""

    def __init__(self) -> None:
        self._components: dict[str, Any] = {}

    def register(self, name: str, component: Any) -> None:
        self._components[name] = component

    def get(self, name: str, default: Any = None) -> Any:
        return self._components.get(name, default)
