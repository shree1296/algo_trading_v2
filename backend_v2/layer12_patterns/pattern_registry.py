from __future__ import annotations

from backend_v2.core.registry import ServiceRegistry


class PatternRegistry:
    """Register Layer 12 services in the shared service registry."""

    def __init__(self, registry: ServiceRegistry | None = None) -> None:
        self.registry = registry or ServiceRegistry()

    def register_all(self, pattern_manager, pattern_discovery, feature_importance, market_behavior, pattern_runtime) -> None:
        self.registry.register("pattern_manager", pattern_manager)
        self.registry.register("pattern_discovery", pattern_discovery)
        self.registry.register("feature_importance", feature_importance)
        self.registry.register("market_behavior", market_behavior)
        self.registry.register("pattern_runtime", pattern_runtime)
