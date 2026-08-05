from __future__ import annotations

from threading import RLock
from typing import Any

from backend_v2.core.event_bus import event_bus
from backend_v2.storage.portfolio_repository import PortfolioRepository

from .portfolio_engine import PortfolioEngine


class PortfolioManager:
    """Coordinate portfolio-level analysis, persistence, and event publication."""

    def __init__(self, repository: PortfolioRepository | None = None, engine: PortfolioEngine | None = None, bus: Any = None) -> None:
        self.repository = repository or PortfolioRepository()
        self.engine = engine or PortfolioEngine(repository=self.repository)
        self.bus = bus or event_bus
        self._lock = RLock()

    def analyze_portfolio(self, payload: dict[str, Any] | None = None) -> dict[str, Any]:
        with self._lock:
            result = self.engine.analyze(payload)
            if result.get("valid"):
                self.bus.publish_threadsafe("CORRELATION_UPDATED_EVENT", result["correlation"])
                self.bus.publish_threadsafe("EXPOSURE_UPDATED_EVENT", result["exposure"])
                self.bus.publish_threadsafe("SECTOR_RISK_EVENT", result["sector_risk"])
                self.bus.publish_threadsafe("INDEX_RISK_EVENT", result["index_risk"])
                self.bus.publish_threadsafe("HEDGE_RECOMMENDATION_EVENT", result["hedge"])
                self.bus.publish_threadsafe("PORTFOLIO_PROBABILITY_EVENT", result["probability"])
                self.bus.publish_threadsafe("PORTFOLIO_SUMMARY_EVENT", result["summary"])
            return result
