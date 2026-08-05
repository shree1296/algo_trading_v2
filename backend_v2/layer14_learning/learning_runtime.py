from __future__ import annotations

from typing import Any

from backend_v2.core.event_bus import event_bus
from backend_v2.layer14_learning.learning_registry import LearningRegistry


class LearningRuntime:
    """Initialize Layer 14 runtime and subscribe to analytics and pattern events."""

    def __init__(self, bus: Any = None, registry: Any = None, manager: Any = None) -> None:
        self.bus = bus or event_bus
        self.registry = registry or LearningRegistry()
        self.manager = manager

    def initialize(self) -> None:
        if self.manager is None:
            raise RuntimeError("LearningManager is required.")

        self.bus.subscribe("ANALYTICS_UPDATED_EVENT", self.manager.handle_analytics_updated)
        self.bus.subscribe("PATTERN_LIBRARY_UPDATED_EVENT", self.manager.handle_pattern_library_updated)
        self.registry.register_all(

            self.manager,
            self.manager.adaptive_learning,
            self.manager.adaptive_learning.weight_optimizer,
            self.manager.adaptive_learning.threshold_optimizer,
            self.manager.version_manager,
            self,
        )
