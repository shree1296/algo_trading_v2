from __future__ import annotations

from typing import Any

from .risk_engine import RiskEngine
from .risk_manager import RiskManager
from .capital_manager import CapitalManager


class RiskRuntime:
    """Runtime wrapper for the risk layer.

    LifecycleManager MUST inject (or default-construct) all dependencies.
    """

    def __init__(
        self,
        bus: Any = None,
        risk_engine: RiskEngine | None = None,
        capital_manager: CapitalManager | None = None,
        manager: RiskManager | None = None,
    ) -> None:
        if risk_engine is None:
            risk_engine = RiskEngine(capital_manager=capital_manager or CapitalManager())
        if manager is None:
            manager = RiskManager(
                bus=bus,
                risk_engine=risk_engine,
            )
        self.manager = manager
        self.risk_engine = risk_engine

    def initialize(self) -> None:
        self.manager.initialize()
