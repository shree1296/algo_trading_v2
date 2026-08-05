from __future__ import annotations

from typing import Any


class CapitalRegistry:
    def __init__(self, registry: Any) -> None:
        self.registry = registry

    def register(self, name: str, service: Any) -> None:
        self.registry.register(name, service)
