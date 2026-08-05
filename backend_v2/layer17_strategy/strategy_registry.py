from __future__ import annotations

from typing import Any

from backend_v2.core.registry import ServiceRegistry


class StrategyRegistry:
    """Register Layer 17 strategy services in the shared service registry."""

    def __init__(self, registry: ServiceRegistry | None = None) -> None:
        self.registry = registry or ServiceRegistry()
        self._strategies: dict[str, dict[str, Any]] = {}

    def register_all(self, strategy_manager: Any, strategy_engine: Any, strategy_runtime: Any, market_context: Any, strategy_weights: Any, strategy_validator: Any, strategy_selector: Any) -> None:
        self.registry.register("strategy_manager", strategy_manager)
        self.registry.register("strategy_engine", strategy_engine)
        self.registry.register("strategy_runtime", strategy_runtime)
        self.registry.register("market_context", market_context)
        self.registry.register("strategy_weights", strategy_weights)
        self.registry.register("strategy_validator", strategy_validator)
        self.registry.register("strategy_selector", strategy_selector)

    def register_strategy(self, name: str, version: str = "v1", handler: Any | None = None, metadata: dict[str, Any] | None = None) -> None:
        entry = {
            "name": name,
            "version": version,
            "handler": handler,
            "metadata": metadata or {},
        }
        versions = self._strategies.setdefault(name, {})
        versions[version] = entry
        self.registry.register(f"strategy:{name}:{version}", entry)

    def load_strategy(self, name: str, version: str | None = None) -> dict[str, Any] | None:
        versions = self._strategies.get(name, {})
        if not versions:
            return None
        selected_version = version or sorted(versions.keys())[-1]
        return versions[selected_version]

    def list_strategies(self) -> dict[str, dict[str, Any]]:
        result: dict[str, dict[str, Any]] = {}
        for name, versions in self._strategies.items():
            latest_version = sorted(versions.keys())[-1]
            result[name] = versions[latest_version]
        return result
