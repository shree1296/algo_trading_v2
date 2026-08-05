from __future__ import annotations

from threading import RLock
from typing import Any

from backend_v2.core.event_bus import event_bus


class PortfolioRuntime:
    """Subscribe the portfolio layer to runtime portfolio and monitoring events."""

    def __init__(self, bus: Any = None, manager: Any = None) -> None:
        self.bus = bus or event_bus
        self.manager = manager
        self._lock = RLock()

    def initialize(self) -> None:
        with self._lock:
            if self.manager is None:
                return
            self.bus.subscribe("PORTFOLIO_UPDATED_EVENT", self.manager.analyze_portfolio)
            self.bus.subscribe("MARKET_REGIME_EVENT", self.manager.analyze_portfolio)
