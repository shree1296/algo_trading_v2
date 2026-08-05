from __future__ import annotations

from typing import Any

from backend_v2.core.event_bus import event_bus


class StrategyRuntime:
    """Subscribe the strategy layer to market and monitoring events."""

    def __init__(self, bus: Any = None, manager: Any = None) -> None:
        self.bus = bus or event_bus
        self.manager = manager

    def initialize(self) -> None:
        if self.manager is None:
            return
        self.bus.subscribe("REGIME_CHANGED_EVENT", self.manager.select_active_strategies)
        self.bus.subscribe("PATTERN_DISCOVERED_EVENT", self.manager.select_active_strategies)
        self.bus.subscribe("MODEL_UPDATED_EVENT", self.manager.select_active_strategies)
        self.bus.subscribe("MONITORING_ALERT_EVENT", self.manager.select_active_strategies)
