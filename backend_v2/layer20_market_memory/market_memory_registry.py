from __future__ import annotations

from typing import Any

from backend_v2.core.registry import ServiceRegistry


class MarketMemoryRegistry:
    """Register Layer 20 market memory services in the shared service registry."""

    def __init__(self, registry: ServiceRegistry | None = None) -> None:
        self.registry = registry or ServiceRegistry()

    def register_all(self, market_memory_manager: Any, market_memory_engine: Any, market_memory_runtime: Any) -> None:
        self.registry.register("market_memory_manager", market_memory_manager)
        self.registry.register("market_memory_engine", market_memory_engine)
        self.registry.register("market_memory_runtime", market_memory_runtime)
