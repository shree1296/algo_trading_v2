from __future__ import annotations

from typing import Any

from backend_v2.core.event_bus import event_bus

from .pattern_manager import PatternManager
from .pattern_registry import PatternRegistry


class PatternRuntime:
    """Initialize Layer 12 services and register them with the runtime."""

    def __init__(self, bus: Any = None, repository: Any = None, registry: Any = None) -> None:
        self.bus = bus or event_bus
        self.repository = repository
        self.registry = registry or PatternRegistry()
        self.pattern_manager = PatternManager(bus=self.bus, repository=self.repository)

    def initialize(self) -> None:
        self.pattern_manager.initialize()
        self.registry.register_all(
            self.pattern_manager,
            self.pattern_manager.pattern_discovery,
            self.pattern_manager.feature_importance,
            self.pattern_manager.market_behavior,
            self,
        )
