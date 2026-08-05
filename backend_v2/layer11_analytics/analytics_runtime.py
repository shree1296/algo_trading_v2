from __future__ import annotations

from typing import Any

from backend_v2.core.event_bus import event_bus

from .analytics_manager import AnalyticsManager


class AnalyticsRuntime:
    """Runtime wrapper for the analytics layer."""

    def __init__(self, manager: AnalyticsManager | None = None, bus: Any = None) -> None:
        self.manager = manager or AnalyticsManager()
        self.bus = bus or event_bus

    def initialize(self) -> None:
        self.manager.initialize()
