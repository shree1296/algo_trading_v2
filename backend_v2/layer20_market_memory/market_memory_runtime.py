from __future__ import annotations

from typing import Any

from backend_v2.core.event_bus import event_bus


class MarketMemoryRuntime:
    """Subscribe market memory to historical context events."""

    def __init__(self, manager: Any | None = None, bus: Any | None = None) -> None:
        self.manager = manager
        self.bus = bus or event_bus
        self._initialized = False

    def start(self) -> None:
        if self._initialized:
            return
        if self.manager is None:
            return

        self.bus.subscribe("MARKET_REGIME_EVENT", lambda payload: self.manager.record_event("MARKET_REGIME_EVENT", payload))
        self.bus.subscribe("PORTFOLIO_SUMMARY_EVENT", lambda payload: self.manager.record_event("PORTFOLIO_SUMMARY_EVENT", payload))
        self.bus.subscribe("STRATEGY_SELECTED_EVENT", lambda payload: self.manager.record_event("STRATEGY_SELECTED_EVENT", payload))
        self.bus.subscribe("OPTION_CHAIN_UPDATED_EVENT", lambda payload: self.manager.record_event("OPTION_CHAIN_UPDATED_EVENT", payload))
        self.bus.subscribe("ANALYTICS_UPDATED_EVENT", lambda payload: self.manager.record_event("ANALYTICS_UPDATED_EVENT", payload))
        self.bus.subscribe("PATTERN_DISCOVERED_EVENT", lambda payload: self.manager.record_event("PATTERN_DISCOVERED_EVENT", payload))
        self.bus.subscribe("SIGNAL_GENERATED_EVENT", lambda payload: self.manager.record_event("SIGNAL_GENERATED_EVENT", payload))

        self._initialized = True

