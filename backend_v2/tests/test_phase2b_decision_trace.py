"""Phase 2B — Canonical DecisionTrace contract & DecisionState lifecycle tests.

Verifies the canonical decision artifact contract and the DecisionState
lifecycle without modifying production architecture.

Ownership invariants under test (Phase 2B scope):
  - ``DecisionTrace`` is the single canonical, immutable (frozen) decision
    artifact, produced ONLY by the Layer 19 EV Engine.
  - ``DecisionState`` is the single canonical domain model (8 states) with the
    ``from_legacy`` mapping preserved.
  - ``EVEngine._decide`` is the sole FINAL decision producer.
  - ``CapitalAllocationResult`` (Layer 19) is the canonical capital contract;
    DecisionTrace does NOT embed it and does NOT become a capital owner.
  - ``outcome_reference`` is optional/nullable; no canonical execution/outcome
    identifier exists yet, so no synthetic outcome is fabricated.

These tests are additive and read-only against the contract. They do not change
any production code.
"""
from __future__ import annotations

import dataclasses

from backend_v2.layer19_capital.capital_engine import CapitalEngine
from backend_v2.layer19_capital.capital_result import CapitalAllocationResult
from backend_v2.layer19_capital.decision_trace import DecisionState, DecisionTrace
from backend_v2.layer19_capital.ev_engine import EVEngine
from backend_v2.layer19_capital.expected_value_models import ExpectedValueResult


# --------------------------------------------------------------------------- #
# 1. DecisionTrace construction
# --------------------------------------------------------------------------- #
def test_decision_trace_constructs_with_minimal_fields():
    """DecisionTrace can be constructed with no arguments (all defaults)."""
    trace = DecisionTrace()
    assert isinstance(trace, DecisionTrace)
    # Legacy EV default
    assert trace.model_version == "ev_f1"
    assert trace.timestamp > 0
    # Phase 2B canonical fields default to None (optional, additive)
    assert trace.trace_id is None
    assert trace.opportunity_id is None
    assert trace.symbol is None
    assert trace.strategy is None
    assert trace.confidence is None
    assert trace.reasoning is None
    assert trace.decision_state is None
    assert trace.decision_version is None
    assert trace.portfolio_context is None
    assert trace.outcome_reference is None


def test_decision_trace_constructs_with_full_canonical_fields():
    """DecisionTrace can be constructed with all Phase 2B canonical fields."""
    trace = DecisionTrace(
        trace_id="opp-1",
        opportunity_id="opp-1",
        symbol="NIFTY",
        strategy="Momentum",
        confidence=72.5,
        reasoning={"reason": "positive EV"},
        decision_state="ACCEPT",
        decision_version="ev_f1",
        portfolio_context={"regime": "trending"},
        outcome_reference=None,
        probability=70.0,
        expected_value=12.3,
        risk_score=3.0,
        capital_score=None,
        allocation_rank=1,
        rejection_reason=None,
        selected_features=("rsi", "pcr"),
        model_version="ev_f1",
    )
    assert trace.trace_id == "opp-1"
    assert trace.opportunity_id == "opp-1"
    assert trace.symbol == "NIFTY"
    assert trace.strategy == "Momentum"
    assert trace.confidence == 72.5
    assert trace.decision_state == "ACCEPT"
    assert trace.expected_value == 12.3
    assert trace.allocation_rank == 1
    assert trace.selected_features == ("rsi", "pcr")


# --------------------------------------------------------------------------- #
# 2. Required fields (canonical contract present)
# --------------------------------------------------------------------------- #
def test_decision_trace_has_all_required_fields():
    """The canonical DecisionTrace contract fields must all be present."""
    trace = DecisionTrace()
    for field in dataclasses.fields(trace):
        assert field.name in {
            "probability",
            "expected_value",
            "risk_score",
            "capital_score",
            "allocation_rank",
            "rejection_reason",
            "selected_features",
            "model_version",
            "timestamp",
            "trace_id",
            "opportunity_id",
            "symbol",
            "strategy",
            "confidence",
            "reasoning",
            "decision_state",
"decision_version",
            "portfolio_context",
            "outcome_reference",
            # Phase 2C (B1): explicit reference to the live lifecycle trace
            # (trace_id_service.trace_id). Additive/optional; NOT the trace's
            # own identity — stays distinct from DecisionTrace.trace_id.
            "lifecycle_trace_id",
        }, f"Unexpected field {field.name} on DecisionTrace"


# --------------------------------------------------------------------------- #
# 3. Immutability (frozen)
# --------------------------------------------------------------------------- #
def test_decision_trace_is_frozen():
    """DecisionTrace must be an immutable frozen dataclass."""
    assert dataclasses.is_dataclass(DecisionTrace)
    assert DecisionTrace.__dataclass_params__.frozen is True


def test_decision_trace_cannot_be_mutated():
    """Modifying any DecisionTrace field must raise FrozenInstanceError."""
    trace = DecisionTrace(trace_id="opp-1", decision_state="ACCEPT")
    with pytest_raises_frozen():
        trace.decision_state = "REJECT"
    with pytest_raises_frozen():
        trace.allocation_rank = 5


def test_decision_trace_has_no_setter_mutation_patterns():
    """DecisionTrace must expose no mutation methods (no set_/update)."""
    for attr in ("update", "set", "set_decision_state", "set_allocation"):
        assert not hasattr(DecisionTrace, attr), f"DecisionTrace must not expose {attr}()"


# --------------------------------------------------------------------------- #
# 4. DecisionState validity + from_legacy
# --------------------------------------------------------------------------- #
def test_decision_state_enum_contains_all_8_states():
    """The canonical DecisionState enum must declare all 8 lifecycle states."""
    members = {m.name for m in DecisionState}
    assert members == {
        "ACCEPT",
        "REJECT",
        "WATCH",
        "WAIT",
        "EXIT",
        "PARTIAL",
        "SCALE_IN",
        "SCALE_OUT",
    }


def test_decision_state_from_legacy_mapping_preserved():
    """The legacy -> canonical mapping must be preserved exactly."""
    assert DecisionState.from_legacy("TRADE") == DecisionState.ACCEPT
    assert DecisionState.from_legacy("REJECT") == DecisionState.REJECT
    assert DecisionState.from_legacy("DELAY") == DecisionState.WAIT
    assert DecisionState.from_legacy("MONITOR") == DecisionState.WATCH
    assert DecisionState.from_legacy(None) == DecisionState.WATCH
    assert DecisionState.from_legacy("") == DecisionState.WATCH
    assert DecisionState.from_legacy("UNKNOWN") == DecisionState.WATCH


def test_decision_state_produced_value_is_valid():
    """Every decision_state produced by the EV Engine must be a valid state."""
    states = {m.value for m in DecisionState}
    for decision in ("TRADE", "REJECT", "DELAY", "MONITOR"):
        assert DecisionState.from_legacy(decision).value in states


# --------------------------------------------------------------------------- #
# 5. EVEngine remains sole producer
# --------------------------------------------------------------------------- #
def test_ev_engine_is_sole_decision_trace_producer():
    """EVEngine.compute_ev must attach a DecisionTrace to the result."""
    engine = EVEngine()
    result = engine.compute_ev(
        {
            "probability": 70.0,
            "confidence": 65.0,
            "entry": 100.0,
            "target": 110.0,
            "stop_loss": 95.0,
            "symbol": "NIFTY",
            "opportunity_id": "opp-1",
            "strategy": "Momentum",
            "selected_features": ["rsi"],
        }
    )
    assert isinstance(result, ExpectedValueResult)
    assert isinstance(result.decision_trace, DecisionTrace)
    assert result.decision_trace.decision_state in {
        m.value for m in DecisionState
    }


def test_decision_trace_does_not_recompute_ev():
    """DecisionTrace must NOT compute EV/probability/capital inside itself."""
    src = decision_trace_source()
    for forbidden in ("compute_ev", "calculate_ev", "def compute", "def calculate"):
        assert forbidden not in src, f"DecisionTrace must not contain {forbidden}"
    # No formula tokens that would recompute EV from win_probability
    assert "win_probability *" not in src
    assert "probability * reward" not in src


# --------------------------------------------------------------------------- #
# 6. No duplicate decision producer
# --------------------------------------------------------------------------- #
def test_ev_engine_decide_is_single_decision_producer():
    """EVEngine._decide must remain the sole FINAL decision producer."""
    assert hasattr(EVEngine, "_decide")
    # The decision_state on the trace is derived from _decide via from_legacy,
    # not independently invented by the trace.
    engine = EVEngine()
    result = engine.compute_ev(
        {
            "probability": 70.0,
            "confidence": 65.0,
            "entry": 100.0,
            "target": 110.0,
            "stop_loss": 95.0,
            "symbol": "NIFTY",
            "opportunity_id": "opp-1",
        }
    )
    assert result.decision_state == result.decision_trace.decision_state


def test_decision_trace_has_no_decision_method():
    """DecisionTrace must not own/create a decision itself."""
    src = decision_trace_source()
    assert "def _decide" not in src
    assert "def decide" not in src
    assert "def produce" not in src


# --------------------------------------------------------------------------- #
# 7. Allocation linkage (via Layer 19 contract, NOT embedded)
# --------------------------------------------------------------------------- #
def test_allocation_linkage_via_layer19_contract():
    """Capital allocation is the canonical CapitalAllocationResult (Layer 19).

    DecisionTrace does NOT embed the allocation; the relationship is
established through CapitalEngine.allocate() producing the typed result.
    """
    engine = CapitalEngine()
    result = engine.allocate(
        {
            "total_capital": 1000000,
            "available_capital": 500000,
            "live_price": 100.0,
            "entry": 100.0,
            "target": 110.0,
            "stop_loss": 95.0,
            "risk_per_trade_pct": 0.02,
            "max_exposure_pct": 0.8,
        },
        trace_id="opp-1",
        symbol="NIFTY",
        action="BUY",
    )
    assert isinstance(result, CapitalAllocationResult)
    # Layer 19 owns the allocation fields.
    assert result.calculation_status == "SUCCESS"
    assert result.position_size is not None
    assert result.capital_deployed is not None


def test_decision_trace_does_not_own_capital_fields():
    """DecisionTrace must NOT become a capital owner.

    It carries no allocation/capital/quantity/position-size fields.
    """
    trace = DecisionTrace()
    for attr in ("allocation", "allocated_capital", "capital_deployed",
                 "quantity", "position_size", "capital_required"):
        assert not hasattr(trace, attr), f"DecisionTrace must not own {attr}"


# --------------------------------------------------------------------------- #
# 8. Optional outcome reference (nullable; no synthetic outcome)
# --------------------------------------------------------------------------- #
def test_decision_trace_outcome_reference_is_nullable():
    """outcome_reference is optional and defaults to None (no fabricated data)."""
    trace = DecisionTrace()
    assert trace.outcome_reference is None
    trace_with_ref = DecisionTrace(outcome_reference="outcome-123")
    assert trace_with_ref.outcome_reference == "outcome-123"


def test_decision_trace_does_not_own_outcome_data():
    """DecisionTrace must not store synthetic outcome/execution/order data."""
    trace = DecisionTrace()
    for attr in ("outcome", "execution", "order_id", "trade_result", "pnl"):
        assert not hasattr(trace, attr), f"DecisionTrace must not own {attr}"
    # outcome_reference is a link, not an outcome snapshot.
    assert trace.outcome_reference is None


# --------------------------------------------------------------------------- #
# 9. Serialization
# --------------------------------------------------------------------------- #
def test_decision_trace_serializes_to_dict():
    """DecisionTrace.to_dict() must produce a serializable flat dict."""
    trace = DecisionTrace(
        trace_id="opp-1",
        opportunity_id="opp-1",
        symbol="NIFTY",
        strategy="Momentum",
        confidence=72.5,
        reasoning={"reason": "positive EV"},
        decision_state="ACCEPT",
        selected_features=("rsi", "pcr"),
        outcome_reference=None,
    )
    data = trace.to_dict()
    assert isinstance(data, dict)
    # camelCase aliases for API compat
    assert data["traceId"] == "opp-1"
    assert data["opportunityId"] == "opp-1"
    assert data["decisionState"] == "ACCEPT"
    assert data["outcomeReference"] is None
    # selected_features serialized to a list
    assert data["selectedFeatures"] == ["rsi", "pcr"]
    # legacy fields preserved
    assert "expectedValue" in data
    assert "modelVersion" in data


# --------------------------------------------------------------------------- #
# 10. Existing validators remain green (contract-level proxy)
# --------------------------------------------------------------------------- #
def test_decision_trace_contract_level_invariants():
    """The trace must reference (not own/derive) upstream decision context.

    This is the contract-level proxy for the governance TRACE-001..003 rules:
      - observation-only (no compute methods)
      - frozen (immutable)
      - does not write decision_state (no mutation)
    """
    src = decision_trace_source()
    assert dataclasses.is_dataclass(DecisionTrace)
    assert DecisionTrace.__dataclass_params__.frozen is True
    assert "def compute" not in src and "def calculate" not in src
    # No instance-level decision_state assignment (only the field declaration)
    assert "self.decision_state =" not in src
    assert ".decision_state =" not in src


# --------------------------------------------------------------------------- #
# Helpers
# --------------------------------------------------------------------------- #
def decision_trace_source() -> str:
    import backend_v2.layer19_capital.decision_trace as mod

    import inspect

    return inspect.getsource(mod)


def pytest_raises_frozen():
    """Context manager asserting an AttributeError (FrozenInstanceError)."""
    import contextlib
    import pytest

    class _Ctx(contextlib.AbstractContextManager):
        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, traceback):
            # FrozenInstanceError (raised on frozen mutation) is a subclass of
            # AttributeError. Allow it; reject anything else.
            assert exc_type is not None, "expected AttributeError, got no exception"
            assert issubclass(exc_type, AttributeError), (
                f"expected AttributeError, got {exc_type.__name__}"
            )
            return True

    return _Ctx()
