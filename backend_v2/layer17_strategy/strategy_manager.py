from __future__ import annotations

from threading import RLock
from typing import Any

from backend_v2.core.event_bus import event_bus
from backend_v2.storage.strategy_repository import StrategyRepository

from .strategy_engine import StrategyEngine


class StrategyManager:
    """Coordinate strategy activation, selection, and event publication."""

    def __init__(self, repository: StrategyRepository | None = None, engine: StrategyEngine | None = None, bus: Any = None) -> None:
        self.repository = repository or StrategyRepository()
        self.engine = engine or StrategyEngine(repository=self.repository)
        self.bus = bus or event_bus
        self._lock = RLock()

    def select_active_strategies(self, payload: dict[str, Any] | None = None) -> dict[str, Any] | None:
        with self._lock:
            result = self.engine.select(payload)
            self.repository.save("ACTIVE_STRATEGIES", {"active_strategies": result["active_strategies"], "weights": result["weights"], "context": result["context"]})
            self.repository.save("STRATEGY_PERFORMANCE", {"active_strategies": result["active_strategies"], "weights": result["weights"]})
            self.bus.publish_threadsafe("ACTIVE_STRATEGIES_EVENT", result)
            self.bus.publish_threadsafe("STRATEGY_SELECTED_EVENT", result)
            self.bus.publish_threadsafe("STRATEGY_WEIGHTS_EVENT", result)
            return result

    def activate_strategy(self, name: str, reason: str | None = None) -> dict[str, Any]:
        with self._lock:
            self.repository.save("STRATEGY_HISTORY", {"action": "ACTIVATED", "strategy": name, "reason": reason})
            self.repository.save("ACTIVE_STRATEGIES", {"action": "ACTIVATED", "strategy": name, "reason": reason})
            self.bus.publish_threadsafe("ACTIVE_STRATEGIES_EVENT", {"strategy": name, "action": "ACTIVATED", "reason": reason})
            return {"strategy": name, "action": "ACTIVATED", "reason": reason}

    def disable_strategy(self, name: str, reason: str | None = None) -> dict[str, Any]:
        with self._lock:
            self.repository.save("STRATEGY_HISTORY", {"action": "DISABLED", "strategy": name, "reason": reason})
            self.repository.save("ACTIVE_STRATEGIES", {"action": "DISABLED", "strategy": name, "reason": reason})
            self.bus.publish_threadsafe("ACTIVE_STRATEGIES_EVENT", {"strategy": name, "action": "DISABLED", "reason": reason})
            return {"strategy": name, "action": "DISABLED", "reason": reason}

    def enable_strategy(self, name: str, reason: str | None = None) -> dict[str, Any]:
        with self._lock:
            self.repository.save("STRATEGY_HISTORY", {"action": "ENABLED", "strategy": name, "reason": reason})
            self.repository.save("ACTIVE_STRATEGIES", {"action": "ENABLED", "strategy": name, "reason": reason})
            self.bus.publish_threadsafe("ACTIVE_STRATEGIES_EVENT", {"strategy": name, "action": "ENABLED", "reason": reason})
            return {"strategy": name, "action": "ENABLED", "reason": reason}
