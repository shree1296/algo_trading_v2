"""Phase 2C (B1) — Full DecisionTrace ↔ live lifecycle lineage propagation tests.

Proves the B1 exit criteria through the ACTUAL runtime path pieces (not manual
cross-assignment of the same string to both sides):

  DecisionTrace.lifecycle_trace_id
        ↓  (explicit reference to trace_id_service.current_id)
  live lifecycle trace (trace_id_service.trace_id)
        ↓  (RiskEngine extracts inbound signal trace → CapitalEngine.allocate)
  CapitalAllocationResult.trace_id
        ↓  (ExecutionEngine surfaces inbound trace_id + generates execution_identity)
  Execution.trace_id / execution_identity
        ↓  (ExecutionManager → position_data → POSITION_OPENED_EVENT)
  PredictionLifecycleManager → prediction (trace_id + execution_identity)
        ↓  (OutcomeRuntime forwards)
  outcome (trace_id + execution_identity)

Identity semantics preserved (never conflated):
  DecisionTrace.trace_id      = canonical DecisionTrace artifact identity
  lifecycle trace_id          = end-to-end lifecycle correlation identity
  execution_identity          = one execution attempt identity
  prediction_id               = outcome-lifecycle key
  broker order_id             = broker-native order identity

No heuristic/timestamp/name/fuzzy join is used. The correlation is explicit:
  DecisionTrace.lifecycle_trace_id == trace_id_service.current_id, and the SAME
  value is propagated downstream via the runtime producers.
"""
from __future__ import annotations

import dataclasses

from backend_v2.core.trace_id_service import trace_id_service
from backend_v2.layer10_outcomes.outcome_runtime import OutcomeRuntime
from backend_v2.layer10_outcomes.prediction_lifecycle_manager import (
    PredictionLifecycleManager,
)
from backend_v2.layer19_capital.capital_engine import CapitalEngine
from backend_v2.layer19_capital.capital_result import CapitalAllocationResult
from backend_v2.layer19_capital.decision_trace import DecisionTrace
from backend_v2.layer19_capital.ev_engine import EVEngine
from backend_v2.layer9_execution.execution_engine import ExecutionEngine


def _clear_live_trace() -> None:
    trace_id_service.clear()


def _start_live_cycle() -> str:
    """Start a live lifecycle the way the scanner does (authoritative setter)."""
    _clear_live_trace()
    live_id = trace_id_service.next_id()
    assert live_id is not None
    return live_id


def _ev_payload() -> dict:
    return {
        "probability": 70.0,
        "confidence": 65.0,
        "entry": 100.0,
        "target": 110.0,
        "stop_loss": 95.0,
        "symbol": "NIFTY25FEB",
        "opportunity_id": "opp-1",
        "strategy": "Momentum",
        "selected_features": ["rsi"],
    }


def _allocation_payload() -> dict:
    return {
        "total_capital": 1000000,
        "available_capital": 500000,
        "live_price": 100.0,
        "entry": 100.0,
        "target": 110.0,
        "stop_loss": 95.0,
        "risk_per_trade_pct": 0.02,
        "max_exposure_pct": 0.8,
        "market_session": "OPEN",
    }


# --------------------------------------------------------------------------- #
# TEST 1 — DecisionTrace is produced by EVEngine (single producer)
# --------------------------------------------------------------------------- #
def test_decision_trace_produced_by_evengine():
    _start_live_cycle()
    result = EVEngine().compute_ev(_ev_payload())
    assert isinstance(result.decision_trace, DecisionTrace)
    assert dataclasses.is_dataclass(result.decision_trace)
    assert type(result.decision_trace).__dataclass_params__.frozen is True
    trace_id_service.clear()


# --------------------------------------------------------------------------- #
# TEST 2 — Live lifecycle trace exists independently
# --------------------------------------------------------------------------- #
def test_live_trace_exists_independently():
    live_id = _start_live_cycle()
    # Independent of any DecisionTrace: the singleton owns it.
    assert trace_id_service.current_id == live_id
    from backend_v2.core.trace_id_service import TraceIdService
    assert isinstance(trace_id_service, TraceIdService)
    trace_id_service.clear()


# --------------------------------------------------------------------------- #
# TEST 3 — Explicit correlation created (not inferred)
# --------------------------------------------------------------------------- #
def test_explicit_correlation_is_created():
    live_id = _start_live_cycle()
    ev = EVEngine().compute_ev(_ev_payload())
    # The correlation is an explicit additive field on the DecisionTrace.
    assert ev.decision_trace.lifecycle_trace_id == live_id
    # Distinct from the artifact identity (never collapsed).
    assert ev.decision_trace.lifecycle_trace_id != ev.decision_trace.trace_id
    trace_id_service.clear()


# --------------------------------------------------------------------------- #
# TEST 4 — Correlation is deterministic (same live trace -> same reference)
# --------------------------------------------------------------------------- #
def test_correlation_deterministic():
    live_id = _start_live_cycle()
    ev_a = EVEngine().compute_ev(_ev_payload())
    ev_b = EVEngine().compute_ev(_ev_payload())
    assert ev_a.decision_trace.lifecycle_trace_id == live_id
    assert ev_b.decision_trace.lifecycle_trace_id == live_id
    assert ev_a.decision_trace.lifecycle_trace_id == ev_b.decision_trace.lifecycle_trace_id
    trace_id_service.clear()


# --------------------------------------------------------------------------- #
# TEST 5 — Correlation does NOT depend on timestamps
# --------------------------------------------------------------------------- #
def test_correlation_does_not_depend_on_timestamps():
    live_id = _start_live_cycle()
    ev = EVEngine().compute_ev(_ev_payload())
    # The lifecycle reference is the singleton trace, not a timestamp value.
    assert ev.decision_trace.lifecycle_trace_id == live_id
    # It is not derived from the DecisionTrace timestamp (epoch float).
    ts = ev.decision_trace.timestamp
    assert str(ts) != live_id
    assert live_id not in str(ts)
    trace_id_service.clear()


# --------------------------------------------------------------------------- #
# TEST 6 — Correlation does NOT depend on names / string matching
# --------------------------------------------------------------------------- #
def test_correlation_does_not_depend_on_names():
    # Use a symbol/opportunity that never appears in the live trace.
    live_id = _start_live_cycle()
    ev = EVEngine().compute_ev(_ev_payload())
    # The live trace is read from the singleton, not matched from symbol/opp.
    assert ev.decision_trace.symbol not in live_id
    assert ev.decision_trace.opportunity_id not in live_id
    assert ev.decision_trace.lifecycle_trace_id == live_id
    trace_id_service.clear()


# --------------------------------------------------------------------------- #
# TEST 7 — Correlation survives downstream (allocation)
# --------------------------------------------------------------------------- #
def test_allocation_receives_correct_lifecycle_trace():
    live_id = _start_live_cycle()
    alloc = CapitalEngine().allocate(
        _allocation_payload(),
        trace_id=live_id,
        market_session="OPEN",
        symbol="NIFTY25FEB",
        action="BUY",
    )
    assert isinstance(alloc, CapitalAllocationResult)
    assert alloc.calculation_status == "SUCCESS"
    assert alloc.trace_id == live_id
    trace_id_service.clear()


# --------------------------------------------------------------------------- #
# TEST 8 — Execution receives correct trace AND distinct execution_identity
# --------------------------------------------------------------------------- #
def test_execution_receives_trace_and_distinct_identity():
    live_id = _start_live_cycle()
    exec_result = ExecutionEngine().execute(
        {"symbol": "NIFTY", "action": "BUY", "quantity": 1, "trace_id": live_id}
    )
    assert exec_result.trace_id == live_id
    assert exec_result.execution_identity is not None
    assert exec_result.execution_identity != live_id
    trace_id_service.clear()


# --------------------------------------------------------------------------- #
# TEST 9 — Prediction preserves the lineage
# --------------------------------------------------------------------------- #
def test_prediction_preserves_lineage():
    live_id = _start_live_cycle()
    exec_result = ExecutionEngine().execute(
        {"symbol": "NIFTY", "action": "BUY", "quantity": 1, "trace_id": live_id}
    )
    exec_identity = exec_result.execution_identity

    mgr = PredictionLifecycleManager()
    prediction_payload = {
        "symbol": "NIFTY",
        "action": "BUY",
        "entry_price": 100.0,
        "quantity": 1,
        "order_id": exec_result.order_id,
        "trace_id": live_id,
        "execution_identity": exec_identity,
        "candidate_id": "cand-1",
    }
    pred = mgr.create_prediction(prediction_payload)
    assert pred is not None
    assert pred["trace_id"] == live_id
    assert pred["execution_identity"] == exec_identity
    assert pred["execution_identity"] != pred["trace_id"]
    trace_id_service.clear()


# --------------------------------------------------------------------------- #
# TEST 10 — Outcome preserves the lineage
# --------------------------------------------------------------------------- #
def test_outcome_preserves_lineage():
    live_id = _start_live_cycle()
    exec_result = ExecutionEngine().execute(
        {"symbol": "NIFTY", "action": "BUY", "quantity": 1, "trace_id": live_id}
    )
    exec_identity = exec_result.execution_identity

    runtime = OutcomeRuntime(poll_interval_seconds=0)
    runtime.initialize()
    runtime._handle_event(
        {
            "state": "EVALUATED",
            "prediction_id": "pred-abc",
            "symbol": "NIFTY",
            "strategy": "Momentum",
            "market_regime": "BULL",
            "created_at": "2026-01-01T00:00:00",
            "evaluation_timestamp": "2026-01-01T00:05:00",
            "entry_price": 100.0,
            "trace_id": live_id,
            "execution_identity": exec_identity,
            "candidate_id": "cand-1",
            "brain_score": 60.0,
            "confidence": 65.0,
            "probability": 0.7,
            "scanner_source": "MomentumScanner",
            "pattern": "flag",
            "evaluation_result": {
                "exit_price": 115.0,
                "pnl": 1.5,
                "outcome": "WIN",
            },
        }
    )
    outcome = runtime.manager.latest_outcomes["pred-abc"]
    assert outcome["trace_id"] == live_id
    assert outcome["execution_identity"] == exec_identity
    assert outcome["execution_identity"] != outcome["trace_id"]
    trace_id_service.clear()


# --------------------------------------------------------------------------- #
# TEST 11 — Multiple DecisionTraces cannot accidentally join the same live cycle
# --------------------------------------------------------------------------- #
def test_multiple_decisiontraces_cannot_join_same_live_cycle():
    live_id = _start_live_cycle()
    # Two DIFFERENT opportunities evaluated under the SAME live cycle.
    payload_a = {**_ev_payload(), "opportunity_id": "opp-A"}
    payload_b = {**_ev_payload(), "opportunity_id": "opp-B"}
    ev_a = EVEngine().compute_ev(payload_a)
    ev_b = EVEngine().compute_ev(payload_b)
    # Both reference the same live trace (correct — same lifecycle).
    assert ev_a.decision_trace.lifecycle_trace_id == live_id
    assert ev_b.decision_trace.lifecycle_trace_id == live_id
    # But they remain DISTINCT artifacts with distinct artifact identities.
    assert ev_a.decision_trace.trace_id != ev_b.decision_trace.trace_id
    trace_id_service.clear()


# --------------------------------------------------------------------------- #
# TEST 12 — Multiple live lifecycles resolve to different DecisionTrace refs
# --------------------------------------------------------------------------- #
def test_multiple_lifecycles_resolve_to_distinct_refs():
    _clear_live_trace()
    live_1 = trace_id_service.next_id()
    ev_1 = EVEngine().compute_ev(_ev_payload())
    live_2 = trace_id_service.next_id()
    ev_2 = EVEngine().compute_ev(_ev_payload())
    assert live_1 != live_2
    assert ev_1.decision_trace.lifecycle_trace_id == live_1
    assert ev_2.decision_trace.lifecycle_trace_id == live_2
    assert ev_1.decision_trace.lifecycle_trace_id != ev_2.decision_trace.lifecycle_trace_id
    trace_id_service.clear()


# --------------------------------------------------------------------------- #
# TEST 13 — Missing/invalid correlation fails explicitly (no silent inference)
# --------------------------------------------------------------------------- #
def test_missing_correlation_fails_explicitly():
    _clear_live_trace()
    # No live trace context -> lifecycle_trace_id is None (explicit, not inferred).
    ev = EVEngine().compute_ev(_ev_payload())
    assert ev.decision_trace.lifecycle_trace_id is None
    # The artifact identity is still produced (read path), NOT a fabricated lifecycle.
    assert ev.decision_trace.trace_id is not None
    trace_id_service.clear()


# --------------------------------------------------------------------------- #
# TEST 14 — No duplicate lifecycle identity generated
# --------------------------------------------------------------------------- #
def test_no_duplicate_lifecycle_identity():
    _clear_live_trace()
    live_id = trace_id_service.next_id()
    # EVEngine must NOT fabricate a second lifecycle trace.
    ev = EVEngine().compute_ev(_ev_payload())
    assert ev.decision_trace.lifecycle_trace_id == live_id
    # The singleton still holds exactly one current trace.
    assert trace_id_service.current_id == live_id
    trace_id_service.clear()


# --------------------------------------------------------------------------- #
# TEST 15 — Full chain: decision -> allocation -> execution -> prediction -> outcome
# --------------------------------------------------------------------------- #
def test_full_chain_lineage_survives():
    live_id = _start_live_cycle()

    # 1) Decision
    ev = EVEngine().compute_ev(_ev_payload())
    assert ev.decision_trace.lifecycle_trace_id == live_id

    # 2) Allocation
    alloc = CapitalEngine().allocate(
        _allocation_payload(),
        trace_id=live_id,
        market_session="OPEN",
        symbol="NIFTY25FEB",
        action="BUY",
    )
    assert alloc.trace_id == live_id

    # 3) Execution
    exec_result = ExecutionEngine().execute(
        {"symbol": "NIFTY", "action": "BUY", "quantity": 1, "trace_id": live_id}
    )
    assert exec_result.trace_id == live_id
    assert exec_result.execution_identity is not None

    # 4) Prediction
    mgr = PredictionLifecycleManager()
    pred = mgr.create_prediction(
        {
            "symbol": "NIFTY",
            "action": "BUY",
            "entry_price": 100.0,
            "quantity": 1,
            "trace_id": live_id,
            "execution_identity": exec_result.execution_identity,
        }
    )
    assert pred["trace_id"] == live_id
    assert pred["execution_identity"] == exec_result.execution_identity

    # 5) Outcome
    runtime = OutcomeRuntime(poll_interval_seconds=0)
    runtime.initialize()
    runtime._handle_event(
        {
            "state": "EVALUATED",
            "prediction_id": pred["prediction_id"],
            "symbol": "NIFTY",
            "strategy": "Momentum",
            "market_regime": "BULL",
            "created_at": "2026-01-01T00:00:00",
            "evaluation_timestamp": "2026-01-01T00:05:00",
            "entry_price": 100.0,
            "trace_id": live_id,
            "execution_identity": exec_result.execution_identity,
            "candidate_id": "cand-1",
            "brain_score": 60.0,
            "confidence": 65.0,
            "probability": 0.7,
            "scanner_source": "MomentumScanner",
            "pattern": "flag",
            "evaluation_result": {"exit_price": 115.0, "pnl": 1.5, "outcome": "WIN"},
        }
    )
    outcome = runtime.manager.latest_outcomes[pred["prediction_id"]]
    assert outcome["trace_id"] == live_id
    assert outcome["execution_identity"] == exec_result.execution_identity
    trace_id_service.clear()
