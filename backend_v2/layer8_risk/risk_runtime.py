"""
[DEPRECATED] NON-LIVE / ORPHANED

CAP-003 / C2 disposition:
    This module is NOT part of the live capital ownership path. It is an
    orphaned runtime wrapper that is NOT live-wired in the producer lifecycle
    (LIVE_TRADING mode does not initialize it). Its ``capital_manager``
    dependency is the Layer 8 CAP-003 shadow-capital hazard — do NOT re-wire.

DO NOT USE FOR LIVE CAPITAL OWNERSHIP.

CANONICAL OWNER (ENG.CAPITAL / Layer 19):
    Layer 19 = SOLE capital authority.
        backend_v2/layer19_capital/  -> CapitalEngine / CapitalManager /
                                         CapitalAllocationResult
    Layer 8 risk/scoring (RiskEngine) remains the risk-scoring owner but must
    NOT own capital allocation math.

PROHIBITED:
    - Re-register this runtime in the live lifecycle.
    - Let it carry a Layer 8 CapitalManager as a live capital authority.
    - Treat its capital fields as canonical.

Retained in-tree temporarily for compatibility/audit/history. Deletion is
intentionally deferred until a later cleanup phase. Do NOT use this module
for any live capital ownership; do NOT re-wire its Layer 8 CapitalManager
dependency into the runtime graph.
"""

from __future__ import annotations

from typing import Any

from .risk_engine import RiskEngine
from .risk_manager import RiskManager
from .capital_manager import CapitalManager


class RiskRuntime:
    """[DEPRECATED] Runtime wrapper for the risk layer.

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
