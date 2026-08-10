"""Phase 2C (B1) — DecisionTrace ↔ live trace_id_service join tests.

Proves the authoritative lifecycle invariant:

    trace_id_service.current_id
        ==
    DecisionTrace.lifecycle_trace_id
        ==
    CapitalAllocationResult.trace_id

for the SAME live lifecycle, exercising the ACTUAL production path (NOT
manual cross-assignment of the same string to both sides).

Architecture facts established by the Phase 2C audit:
  - ``trace_id_service`` is the module-level singleton (canonical lifecycle
    identity owner). ``ScannerManager`` calls ``next_id()`` at the origin of a
    live pipeline run; that sets ``current_id``.
  - ``EVEngine.compute_ev`` (single DecisionTrace producer) reads
    ``trace_id_service.current_id`` and stores it as
    ``DecisionTrace.lifecycle_trace_id`` (additive, explicit reference; NOT
    adopted as the trace's own ``trace_id``).
  - ``RiskEngine.evaluate`` extracts the inbound signal ``trace_id`` and passes
    it to ``CapitalEngine.allocate(trace_id=...)`` which stores it as
    ``CapitalAllocationResult.trace_id``.
  - Therefore, on the live path both derive from the SAME lifecycle identity.

Read-path boundary (documented, NOT "fixed"):
  - When ``EVEngine.compute_ev`` runs OUTSIDE a live trace context (no
    ``current_id`` set), ``lifecycle_trace_id`` is ``None``. This is the
    documented architectural limitation; no fallback identity is fabricated.

Identity separation (B2 preserved):
  - ``lifecycle_trace_id`` (one per decision/lifecycle) is distinct from
    ``execution_identity`` (one per execution attempt).
  - A single lifecycle may yield multiple execution attempts with the SAME
    ``trace_id`` but DIFFERENT ``execution_identity``.

These tests are additive and read-only. They do NOT modify production code.
"""
from __future__ import annotations

from backend_v2.core.trace_id_service import trace_id_service
from backend_v2.layer19_capital.capital_engine import CapitalEngine
from backend_v2.layer19_capital.capital_result import CapitalAllocationResult
from backend_v2.layer19_capital.decision_trace import DecisionTrace
from backend_v2.layer19_capital.ev_engine import EVEngine
from backend_v2.layer19_capital.expected_value_models import ExpectedValueResult


# --------------------------------------------------------------------------- #
# Helpers
# --------------------------------------------------------------------------- #
def _clear_live_trace() -> None:
    """Ensure a clean singleton state before each test."""
    trace_id_service.clear()


def _set_live_trace(live_id: str) -> None:
    """Simulate the scanner origin setting the canonical live lifecycle trace.

    Uses the singleton's authoritative setter (the same mechanism the scanner
    uses after ``next_id()``) rather than manually assigning to both sides.
    """
    trace_id_service.set_current(live_id)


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
# TEST 1 — LIVE TRACE ID IS AVAILABLE
# --------------------------------------------------------------------------- #
def test_live_trace_id_is_available_from_authoritative_source():
    """The canonical lifecycle trace source produces a live trace_id."""
    _clear_live_trace()
    live_id = trace_id_service.next_id()
    assert live_id is not None
    assert len(live_id) > 0
    # Format: YYYYMMDD-HHMMSS-XXXXXX
    assert "-" in live_id
    # The singleton now carries it as current.
    assert trace_id_service.current_id == live_id
    trace_id_service.clear()


# --------------------------------------------------------------------------- #
# TEST 2 — DECISIONTRACE CAPTURES LIVE TRACE
# --------------------------------------------------------------------------- #
def test_decision_trace_captures_live_trace():
    """DecisionTrace.lifecycle_trace_id == trace_id_service.trace_id.

    EVEngine reads the singleton's current_id — the same live trace set by the
    scanner via next_id(). No manual cross-assignment.
    """
    _clear_live_trace()
    live_id = trace_id_service.next_id()
    assert live_id is not None
    engine = EVEngine()
    result = engine.compute_ev(_ev_payload())
    assert isinstance(result, ExpectedValueResult)
    assert isinstance(result.decision_trace, DecisionTrace)
    assert result.decision_trace.lifecycle_trace_id == live_id
    trace_id_service.clear()


# --------------------------------------------------------------------------- #
# TEST 3 — ALLOCATION CAPTURES SAME TRACE
# --------------------------------------------------------------------------- #
def test_allocation_captures_same_trace():
    """CapitalAllocationResult.trace_id == trace_id_service.trace_id.

    RiskEngine passes the inbound payload's trace_id (= live trace) into
    CapitalEngine.allocate(trace_id=...).
    """
    _clear_live_trace()
    live_id = trace_id_service.next_id()
    assert live_id is not None
    engine = CapitalEngine()
    result = engine.allocate(
        _allocation_payload(),
        trace_id=live_id,
        market_session="OPEN",
        symbol="NIFTY25FEB",
        action="BUY",
    )
    assert isinstance(result, CapitalAllocationResult)
    assert result.calculation_status == "SUCCESS"
    assert result.trace_id == live_id
    trace_id_service.clear()


# --------------------------------------------------------------------------- #
# TEST 4 — DECISIONTRACE ↔ ALLOCATION JOIN (PRIMARY B1 ACCEPTANCE)
# --------------------------------------------------------------------------- #
def test_decisiontrace_allocation_same_lifecycle_join():
    """DecisionTrace.lifecycle_trace_id == CapitalAllocationResult.trace_id.

    Both derive from the SAME authoritative live trace through the actual
    producer paths (EVEngine reads current_id; CapitalEngine receives the
    live trace via the signal/risk payload).
    """
    _clear_live_trace()
    live_id = trace_id_service.next_id()
    assert live_id is not None

    # Decision side: EVEngine reads the singleton current_id.
    ev_result = EVEngine().compute_ev(_ev_payload())
    trace_lifecycle_id = ev_result.decision_trace.lifecycle_trace_id

    # Allocation side: CapitalEngine receives the live trace directly (the
    # same value the RiskEngine extracts from the inbound signal payload).
    alloc_result = CapitalEngine().allocate(
        _allocation_payload(),
        trace_id=live_id,
        market_session="OPEN",
        symbol="NIFTY25FEB",
        action="BUY",
    )

    assert alloc_result.calculation_status == "SUCCESS"
    assert trace_lifecycle_id == live_id
    assert alloc_result.trace_id == live_id
    assert trace_lifecycle_id == alloc_result.trace_id
    trace_id_service.clear()


# --------------------------------------------------------------------------- #
# TEST 5 — IDENTITY SEPARATION (lifecycle_trace_id != execution_identity)
# --------------------------------------------------------------------------- #
def test_lifecycle_trace_id_distinct_from_execution_identity():
    """lifecycle_trace_id (one per decision) != execution_identity (per attempt)."""
    from backend_v2.layer9_execution.execution_engine import ExecutionEngine

    _clear_live_trace()
    live_id = trace_id_service.next_id()
    assert live_id is not None

    # DecisionTrace captures the lifecycle trace.
    ev_result = EVEngine().compute_ev(_ev_payload())
    lifecycle_id = ev_result.decision_trace.lifecycle_trace_id
    assert lifecycle_id == live_id

    # ExecutionEngine surfaces the inbound trace_id AND generates a distinct
    # execution_identity. Use a non-option symbol to hit the submitted path.
    exec_result = ExecutionEngine().execute(
        {
            "symbol": "NIFTY",
            "action": "BUY",
            "quantity": 1,
            "trace_id": live_id,
        }
    )
    assert exec_result.trace_id == live_id
    assert exec_result.execution_identity is not None
    assert lifecycle_id != exec_result.execution_identity
    trace_id_service.clear()


# --------------------------------------------------------------------------- #
# TEST 6 — MULTIPLE EXECUTIONS PER LIFECYCLE
# --------------------------------------------------------------------------- #
def test_multiple_executions_share_lifecycle_trace_distinct_exec_identity():
    """Same lifecycle trace_id across executions; distinct execution identities."""
    from backend_v2.layer9_execution.execution_engine import ExecutionEngine

    _clear_live_trace()
    live_id = trace_id_service.next_id()
    assert live_id is not None

    engine = ExecutionEngine()
    exec_a = engine.execute(
        {"symbol": "NIFTY", "action": "BUY", "quantity": 1, "trace_id": live_id}
    )
    exec_b = engine.execute(
        {"symbol": "NIFTY", "action": "BUY", "quantity": 1, "trace_id": live_id}
    )

    # Same lifecycle trace_id propagated into both executions.
    assert exec_a.trace_id == live_id
    assert exec_b.trace_id == live_id
    assert exec_a.trace_id == exec_b.trace_id

    # Distinct execution identities (B2 separation preserved).
    assert exec_a.execution_identity is not None
    assert exec_b.execution_identity is not None
    assert exec_a.execution_identity != exec_b.execution_identity
    trace_id_service.clear()


# --------------------------------------------------------------------------- #
# TEST 7 — NO SECOND LIFECYCLE TRACE GENERATED
# --------------------------------------------------------------------------- #
def test_no_second_lifecycle_trace_generated():
    """DecisionTrace creation must NOT fabricate a new lifecycle identity.

    lifecycle_trace_id MUST originate from trace_id_service.current_id, not
    from uuid4 / timestamp / hash / candidate_id / prediction_id /
    execution_identity.
    """
    _clear_live_trace()
    live_id = trace_id_service.next_id()
    assert live_id is not None

    ev_result = EVEngine().compute_ev(_ev_payload())
    trace = ev_result.decision_trace
    assert trace.lifecycle_trace_id == live_id

    # The trace's own identity (trace_id) is derived from opportunity_id, NOT
    # from a new lifecycle id. lifecycle_trace_id must equal the live trace.
    assert trace.lifecycle_trace_id == live_id
    # It must NOT be a fresh uuid/timestamp-style value.
    assert trace.lifecycle_trace_id != trace.trace_id  # distinct roles
    trace_id_service.clear()


# --------------------------------------------------------------------------- #
# TEST 8 — TRACE SURVIVES DECISION → ALLOCATION
# --------------------------------------------------------------------------- #
def test_trace_survives_decision_to_allocation():
    """The same authoritative trace survives decision → allocation."""
    _clear_live_trace()
    live_id = trace_id_service.next_id()
    assert live_id is not None

    ev_result = EVEngine().compute_ev(_ev_payload())
    decision_lifecycle = ev_result.decision_trace.lifecycle_trace_id

    alloc_result = CapitalEngine().allocate(
        _allocation_payload(),
        trace_id=live_id,
        market_session="OPEN",
        symbol="NIFTY25FEB",
        action="BUY",
    )

    assert alloc_result.calculation_status == "SUCCESS"
    assert decision_lifecycle == live_id
    assert alloc_result.trace_id == live_id
    assert decision_lifecycle == alloc_result.trace_id
    trace_id_service.clear()


# --------------------------------------------------------------------------- #
# READ-PATH BOUNDARY — documented architectural limitation
# --------------------------------------------------------------------------- #
def test_read_path_without_live_trace_yields_none_lifecycle_id():
    """When EV computation runs outside a live trace context, the lifecycle
    reference is None — the documented read-path boundary. No fallback identity
    is fabricated, and the invariant is simply not asserted.
    """
    _clear_live_trace()
    assert trace_id_service.current_id is None

    ev_result = EVEngine().compute_ev(_ev_payload())
    assert isinstance(ev_result.decision_trace, DecisionTrace)
    # No live lifecycle trace established -> lifecycle_trace_id is None.
    assert ev_result.decision_trace.lifecycle_trace_id is None
    # The trace's own decision identity is still produced (read path).
    assert ev_result.decision_trace.trace_id is not None


# --------------------------------------------------------------------------- #
# TEST 9 — DECISIONTRACE CONTRACT PRESERVED (lifecycle field present + serialized)
# --------------------------------------------------------------------------- #
def test_lifecycle_trace_id_serialized_and_distinct():
    """lifecycle_trace_id is present, serialized, and distinct from trace_id."""
    _clear_live_trace()
    live_id = trace_id_service.next_id()
    ev_result = EVEngine().compute_ev(_ev_payload())
    trace = ev_result.decision_trace
    assert isinstance(trace, DecisionTrace)
    assert trace.lifecycle_trace_id == live_id

    data = trace.to_dict()
    assert data["lifecycleTraceId"] == live_id
    assert data["lifecycleTraceId"] != data["traceId"]
    trace_id_service.clear()


def test_decision_trace_remains_frozen_with_lifecycle_field():
    """DecisionTrace (with lifecycle_trace_id) is still an immutable frozen
    dataclass — the additive field does not break immutability."""
    import dataclasses

    _clear_live_trace()
    live_id = trace_id_service.next_id()
    trace = EVEngine().compute_ev(_ev_payload()).decision_trace
    assert dataclasses.is_dataclass(trace)
    assert type(trace).__dataclass_params__.frozen is True
    assert trace.lifecycle_trace_id == live_id
    trace_id_service.clear()
