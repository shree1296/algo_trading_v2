from __future__ import annotations

from typing import Any


class ResearchRuntime:
    """Subscribe Layer 21 to offline historical research events."""

    def __init__(self, manager: Any | None = None, bus: Any | None = None) -> None:
        self.manager = manager
        self.bus = bus

    def start(self) -> None:
        if self.manager is None or self.bus is None:
            return

        self.bus.subscribe("MODEL_APPROVED_EVENT", lambda payload: self.manager.evaluate_event("MODEL_APPROVED_EVENT", payload))
        self.bus.subscribe("PATTERN_DISCOVERED_EVENT", lambda payload: self.manager.evaluate_event("PATTERN_DISCOVERED_EVENT", payload))
        self.bus.subscribe("ANALYTICS_UPDATED_EVENT", lambda payload: self.manager.evaluate_event("ANALYTICS_UPDATED_EVENT", payload))
        self.bus.subscribe("OUTCOME_EVALUATED_EVENT", lambda payload: self.manager.evaluate_event("OUTCOME_EVALUATED_EVENT", payload))
        self.bus.subscribe("MARKET_MEMORY_SUMMARY_EVENT", lambda payload: self.manager.evaluate_event("MARKET_MEMORY_SUMMARY_EVENT", payload))
        self.bus.subscribe("PORTFOLIO_SUMMARY_EVENT", lambda payload: self.manager.evaluate_event("PORTFOLIO_SUMMARY_EVENT", payload))
