from __future__ import annotations

from typing import Any

from backend_v2.core.event_bus import event_bus
from .explanation_registry import ExplanationRegistry


class ExplanationRuntime:
    """Subscribe Layer 16 explainability to signal events and invoke the manager."""

    def __init__(self, bus: Any = None, registry: Any = None, manager: Any = None) -> None:
        self.bus = bus or event_bus
        self.registry = registry or ExplanationRegistry()
        self.manager = manager

    def initialize(self) -> None:
        self.bus.subscribe("SIGNAL_GENERATED_EVENT", self.manager.generate)
        self.bus.subscribe("MODEL_UPDATED_EVENT", self.manager.generate)
        self.registry.register_all(
            self.manager,
            self.manager.engine,
            self.manager.engine.feature_attribution,
            self.manager.engine.confidence_explainer,
            self.manager.engine.prediction_trace,
            self.manager.engine.decision_summary,
            self,
        )
