from __future__ import annotations

from threading import RLock
from typing import Any

from backend_v2.core.registry import ServiceRegistry


class PortfolioRegistry:
    """Register Layer 18 portfolio services in the shared service registry."""

    def __init__(self, registry: ServiceRegistry | None = None) -> None:
        self.registry = registry or ServiceRegistry()
        self._lock = RLock()

    def register_all(self, portfolio_manager: Any, portfolio_engine: Any, portfolio_runtime: Any, correlation_engine: Any, exposure_engine: Any, sector_risk_engine: Any, index_risk_engine: Any, hedge_recommender: Any, portfolio_probability: Any) -> None:
        with self._lock:
            self.registry.register("portfolio_manager", portfolio_manager)
            self.registry.register("portfolio_engine", portfolio_engine)
            self.registry.register("portfolio_runtime", portfolio_runtime)
            self.registry.register("correlation_engine", correlation_engine)
            self.registry.register("exposure_engine", exposure_engine)
            self.registry.register("sector_risk_engine", sector_risk_engine)
            self.registry.register("index_risk_engine", index_risk_engine)
            self.registry.register("hedge_recommender", hedge_recommender)
            self.registry.register("portfolio_probability", portfolio_probability)
