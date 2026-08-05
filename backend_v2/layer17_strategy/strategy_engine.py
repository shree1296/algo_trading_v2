from __future__ import annotations

from threading import RLock
from typing import Any

from backend_v2.storage.strategy_repository import StrategyRepository

from .market_context import MarketContext
from .strategy_selector import StrategySelector
from .strategy_validator import StrategyValidator
from .strategy_weights import StrategyWeights


class StrategyEngine:
    """Coordinate selection, weighting, and validation of active strategies."""

    def __init__(
        self,
        selector: StrategySelector | None = None,
        weights: StrategyWeights | None = None,
        validator: StrategyValidator | None = None,
        repository: StrategyRepository | None = None,
        market_context: MarketContext | None = None,
    ) -> None:
        self.selector = selector or StrategySelector()
        self.weights = weights or StrategyWeights()
        self.validator = validator or StrategyValidator()
        self.repository = repository or StrategyRepository()
        self.market_context = market_context or MarketContext()
        self._lock = RLock()

    def select(self, payload: dict[str, Any] | None = None) -> dict[str, Any]:
        with self._lock:
            context = self.market_context.evaluate(payload)
            ranked = self.selector.select_active_strategies(context)
            active = [item for item in ranked if item.get("enabled")]
            weight_map = self.weights.calculate(active)
            valid = self.validator.validate(active, weight_map)
            result = {
                "context": context,
                "active_strategies": [item["name"] for item in active],
                "weights": weight_map,
                "valid": valid,
            }
            self.repository.save("ACTIVE_STRATEGIES", {"context": context, "active_strategies": result["active_strategies"], "weights": weight_map})
            self.repository.save("STRATEGY_WEIGHTS", {"weights": weight_map, "context": context})
            return result
