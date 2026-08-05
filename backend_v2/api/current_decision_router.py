"""Current decision endpoint — reads live CurrentDecisionService instead of merging caches.

This router returns a single authoritative decision state maintained by
CurrentDecisionService, which subscribes to EventBus events published by
the layer managers (SignalManager, RiskManager, ExecutionManager, etc.)

Contract:
  - Returns *only* what CurrentDecisionService stores.
  - Never reads SignalManager._cache, RiskManager._cache, etc. directly.
  - Stale signals are automatically reset by the timeout checker.

Future enhancement: consider adding a "pipeline" block to the response that
groups state, state_changed_at, decision_age_ms, and state_age_ms for a
pipeline timeline view in the UI. This would be purely additive.
"""

from __future__ import annotations

from typing import Any, Dict

from fastapi import APIRouter

from backend_v2.core.current_decision_service import current_decision_service

router = APIRouter()


@router.get("/scanner/current-decision")
@router.get("/current-decision")
def current_decision() -> Dict[str, Any]:
    """Return the current decision from CurrentDecisionService.

    State machine values:
      MARKET_CLOSED  → everything "--" or "Market Closed"
      WAITING        → action="WAITING", probability=null, confidence=null
      SCANNING       → action="SCANNING"
      ANALYZING      → action="ANALYZING", probability/confidence available
      SIGNAL_READY   → action="BUY_CALL"/"BUY_PUT", probability/confidence/reasons
      RISK_RUNNING   → risk="RUNNING"
      RISK_PASS      → risk="PASS"
      RISK_FAIL      → risk="FAIL"
      ADAPTIVE_PASS  → adaptive="PASS"
      ADAPTIVE_FAIL  → adaptive="FAIL"
      AUTO_APPROVED  → execution="APPROVED"
      AUTO_BLOCKED   → execution="BLOCKED"
      ORDER_SUBMITTED → execution="ORDER SUBMITTED"
      POSITION_OPEN  → execution="POSITION OPEN"
    """
    return current_decision_service.get_current()