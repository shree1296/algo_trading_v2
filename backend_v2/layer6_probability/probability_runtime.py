from __future__ import annotations

from typing import Any

from backend_v2.core.event_bus import event_bus

from .probability_engine import ProbabilityEngine
from .probability_manager import ProbabilityManager


class ProbabilityRuntime:
    """Bootstrap wrapper for the Layer 6 probability runtime.

    Wires the ProbabilityEngine into ProbabilityManager — both are required
    dependencies that must be injected to satisfy the RuntimeError guard in
    ProbabilityManager.__init__.
    """

    def __init__(
        self,
        bus: Any = None,
        probability_engine: ProbabilityEngine | None = None,
        manager: ProbabilityManager | None = None,
    ) -> None:
        self.bus = bus or event_bus

        if probability_engine is None:
            raise RuntimeError(
                "ProbabilityRuntime(probability_engine=...) must be injected by LifecycleManager"
            )

        self.probability_engine = probability_engine
        self.manager = manager or ProbabilityManager(
            bus=self.bus,
            probability_engine=self.probability_engine,
        )

    def initialize(self) -> None:
        self.manager.initialize()
