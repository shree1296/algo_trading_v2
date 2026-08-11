"""Phase 2C (B5) — Learning consumes authoritative DecisionTrace (Option D).
 
Proves the approved B5 architecture (Option D):
 
    DecisionTrace (EVEngine sole producer, immutable)
        └─ decision_trace_id = DecisionTrace.trace_id
        └─ DecisionTrace.lifecycle_trace_id = trace_id_service.trace_id (1:N, NOT a selector)
    → Prediction.decision_trace_id (persisted)
    → Outcome.decision_trace_id
    → LearningDatasetBuilder (authoritative Prediction + Outcome + decision_trace_id)
    → LearningDatasetRecord (decision_trace_id + lifecycle + execution + prediction identity)
 
Resolution contract:
    resolve(decision_trace_id) → exactly 1 artifact | None (0) | raise (>1, integrity failure)
    NEVER select by lifecycle_trace_id, never infer from timestamps/names/matching values,
    never reconstruct DecisionTrace, never recompute EV/probability/risk/capital.
 
Tests:
  T1  Prediction gets exact decision_trace_id.
  T2  Prediction persists it.
  T3  Outcome preserves it.
  T4  LearningDatasetRecord preserves it.
  T5  Exact reference resolves to one DecisionTrace.
  T6  lifecycle_trace_id is NOT used as selector (1:N).
  T7  Missing reference never fabricates (INCOMPLETE/UNRESOLVED).
  T8  Multiple matches fail deterministically (integrity failure).
  T9  DecisionTrace remains immutable.
  T10 EVEngine remains sole producer.
  T11 execution_identity != lifecycle trace.
  T12 prediction_id != decision_trace_id.
  T13 Learning consumes authoritative DecisionTrace.
  T14 No DecisionTrace reconstruction.
  T15 Duplicate events remain idempotent.
  T16 Restart/replay preserves lineage.
"""
from __future__ import annotations
 
import dataclasses
 
import pytest
 
from backend_v2.core.event_bus import EventBus
from backend_v2.core.trace_id_service import trace_id_service
from backend_v2.layer10_outcomes.learning_dataset_builder import LearningDatasetBuilder
from backend_v2.layer10_outcomes.outcome_runtime import OutcomeRuntime
from backend_v2.layer10_outcomes.prediction_lifecycle_manager import (
    PredictionLifecycleManager,
)
from backend_v2.layer19_capital.decision_trace import DecisionTrace
from backend_v2.layer19_capital.ev_engine import EVEngine
from backend_v2.layer19_capital.ev_repository import EVRepository
from backend_v2.storage.outcome_repository import OutcomeRepository
from backend_v2.storage.prediction_repository import PredictionRepository
 
 
# --------------------------------------------------------------------------- #
# Fixtures / helpers
# --------------------------------------------------------------------------- #
def _clear_live_trace() -> None:
    trace_id_service.clear()
 
 
def _start_live_cycle() -> str:
    _clear_live_trace()
    live_id = trace_id_service.next_id()
    assert live_id is not None
    return live_id
 
 
def _ev_payload(opportunity_id: str) -> dict:
    return {
        "probability": 70.0,
        "confidence": 65.0,
        "entry": 100.0,
        "target": 110.0,
        "stop_loss": 95.0,
        "symbol": "NIFTY25FEB",
        "opportunity_id": opportunity_id,
        "strategy": "Momentum",
        "selected_features": ["rsi"],
    }
 
 
def _produce_decision(ev_repo: EVRepository, opportunity_id: str) -> tuple[DecisionTrace, str]:
    """Produce ONE authoritative DecisionTrace via EVEngine (sole producer)
    and persist it into the shared EVRepository. Returns (trace, lifecycle_id)."""
    live_id = _start_live_cycle()
    engine = EVEngine(repository=ev_repo)
    result = engine.compute_ev(_ev_payload(opportunity_id))
    trace = result.decision_trace
    assert trace.trace_id == opportunity_id  # artifact id = opportunity id here
    return trace, live_id
 
 
def _prediction_payload(
    prediction_id: str,
    trace_id: str,
    execution_identity: str,
    decision_trace_id: str | None,
) -> dict:
    return {
        "prediction_id": prediction_id,
        "symbol": "NIFTY",
        "action": "BUY",
        "entry_price": 100.0,
        "quantity": 1,
        "order_id": "order-1",
        "strategy": "Momentum",
        "market_regime": "BULL",
        "scanner": "MomentumScanner",
        "scanner_source": "MomentumScanner",
        "probability": 0.7,
        "confidence": 65.0,
        "brain_score": 60.0,
        "trace_id": trace_id,
        "execution_identity": execution_identity,
        "candidate_id": "cand-1",
        "decision_trace_id": decision_trace_id,
        "pattern": "flag",
        "regime": "BULL",
        "instrument": {"symbol": "NIFTY"},
        "stop_loss": 95.0,
        "target_price": 115.0,
        "prediction_horizon": 15,
        "created_at": "2026-01-01T00:00:00",
    }
 
 
def _create_authoritative_prediction(
    lifecycle: PredictionLifecycleManager,
    prediction_id: str,
    trace_id: str,
    execution_identity: str,
    decision_trace_id: str | None,
) -> dict:
    lifecycle.create_prediction(
        _prediction_payload(prediction_id, trace_id, execution_identity, decision_trace_id)
    )
    lifecycle.transition_state(prediction_id, "WAITING_FOR_EVALUATION", reason="created")
    lifecycle.transition_state(prediction_id, "EVALUATED", reason="evaluated")
    return lifecycle.get_prediction(prediction_id)
 
 
def _evaluated_event(
    prediction_id: str,
    trace_id: str,
    execution_identity: str,
    decision_trace_id: str | None,
) -> dict:
    return {
        "state": "EVALUATED",
        "prediction_id": prediction_id,
        "symbol": "NIFTY",
        "strategy": "Momentum",
        "market_regime": "BULL",
        "created_at": "2026-01-01T00:00:00",
        "evaluation_timestamp": "2026-01-01T00:05:00",
        "entry_price": 100.0,
        "trace_id": trace_id,
        "execution_identity": execution_identity,
        "candidate_id": "cand-1",
        "decision_trace_id": decision_trace_id,
        "brain_score": 60.0,
        "confidence": 65.0,
        "probability": 0.7,
        "scanner_source": "MomentumScanner",
        "pattern": "flag",
        "evaluation_result": {
            "exit_price": 115.0,
            "pnl": 1.5,
            "pnl_pct": 0.15,
            "outcome": "WIN",
            "correct": True,
            "prediction_correct": True,
            "direction_accuracy": 1.0,
        },
    }
 
 
def _build_runtime(
    bus: EventBus,
    lifecycle: PredictionLifecycleManager,
    outcome_repo: OutcomeRepository,
    ev_repo: EVRepository | None,
) -> OutcomeRuntime:
    runtime = OutcomeRuntime(
        bus=bus,
        prediction_lifecycle_manager=lifecycle,
        poll_interval_seconds=0,
        dataset_repository=outcome_repo,
        ev_repository=ev_repo,
    )
    runtime.manager.bus = bus
    bus.subscribe("PREDICTION_EVALUATED_EVENT", runtime._handle_event)
    return runtime
 
 
# --------------------------------------------------------------------------- #
# T1 — Prediction gets exact decision_trace_id
# --------------------------------------------------------------------------- #
def test_t1_prediction_receives_exact_decision_trace_id(tmp_path):
    pred_repo = PredictionRepository(storage_path=str(tmp_path / "predictions.json"))
    lifecycle = PredictionLifecycleManager(repository=pred_repo, event_bus=None)
 
    live_id = _start_live_cycle()
    trace, _ = _produce_decision(EVRepository(), "opp-T1")
 
    pred = _create_authoritative_prediction(
        lifecycle, "pred-T1", live_id, "exec-T1", trace.trace_id
    )
    assert pred["decision_trace_id"] == trace.trace_id
    trace_id_service.clear()
 
 
# --------------------------------------------------------------------------- #
# T2 — Prediction persists it
# --------------------------------------------------------------------------- #
def test_t2_prediction_persists_decision_trace_id(tmp_path):
    pred_repo = PredictionRepository(storage_path=str(tmp_path / "predictions.json"))
    lifecycle = PredictionLifecycleManager(repository=pred_repo, event_bus=None)
 
    live_id = _start_live_cycle()
    trace, _ = _produce_decision(EVRepository(), "opp-T2")
 
    _create_authoritative_prediction(
        lifecycle, "pred-T2", live_id, "exec-T2", trace.trace_id
    )
    stored = pred_repo.get_prediction("pred-T2")
    assert stored is not None
    assert stored["decision_trace_id"] == trace.trace_id
    trace_id_service.clear()
 
 
# --------------------------------------------------------------------------- #
# T3 — Outcome preserves it
# --------------------------------------------------------------------------- #
def test_t3_outcome_preserves_decision_trace_id(tmp_path):
    pred_repo = PredictionRepository(storage_path=str(tmp_path / "predictions.json"))
    outcome_repo = OutcomeRepository()
    ev_repo = EVRepository()
 
    live_id = _start_live_cycle()
    trace, _ = _produce_decision(ev_repo, "opp-T3")
 
    lifecycle = PredictionLifecycleManager(repository=pred_repo, event_bus=None)
    _create_authoritative_prediction(lifecycle, "pred-T3", live_id, "exec-T3", trace.trace_id)
 
    bus = EventBus()
    runtime = _build_runtime(bus, lifecycle, outcome_repo, ev_repo)
    bus.publish_sync(
        "PREDICTION_EVALUATED_EVENT",
        _evaluated_event("pred-T3", live_id, "exec-T3", trace.trace_id),
    )
 
    outcome = runtime.manager.latest_outcomes["pred-T3"]
    assert outcome["decision_trace_id"] == trace.trace_id
    trace_id_service.clear()
 
 
# --------------------------------------------------------------------------- #
# T4 — LearningDatasetRecord preserves it
# --------------------------------------------------------------------------- #
def test_t4_learning_dataset_record_preserves_decision_trace_id(tmp_path):
    pred_repo = PredictionRepository(storage_path=str(tmp_path / "predictions.json"))
    outcome_repo = OutcomeRepository()
    ev_repo = EVRepository()
 
    live_id = _start_live_cycle()
    trace, _ = _produce_decision(ev_repo, "opp-T4")
 
    lifecycle = PredictionLifecycleManager(repository=pred_repo, event_bus=None)
    _create_authoritative_prediction(lifecycle, "pred-T4", live_id, "exec-T4", trace.trace_id)
 
    bus = EventBus()
    runtime = _build_runtime(bus, lifecycle, outcome_repo, ev_repo)
    bus.publish_sync(
        "PREDICTION_EVALUATED_EVENT",
        _evaluated_event("pred-T4", live_id, "exec-T4", trace.trace_id),
    )
 
    rows = [r for r in outcome_repo.list_dataset() if r.get("prediction_id") == "pred-T4"]
    assert len(rows) == 1
    assert rows[0]["decision_trace_id"] == trace.trace_id
    assert rows[0]["decision_reference"] == "OK"
    trace_id_service.clear()
 
 
# --------------------------------------------------------------------------- #
# T5 — Exact reference resolves to one DecisionTrace (0/1)
# --------------------------------------------------------------------------- #
def test_t5_resolver_returns_exactly_one_artifact():
    ev_repo = EVRepository()
    trace, _ = _produce_decision(ev_repo, "opp-T5")
 
    artifact = ev_repo.get_decision_trace(trace.trace_id)
    assert isinstance(artifact, dict)
    assert artifact["trace_id"] == trace.trace_id
 
    matches = [
        r["decision_trace"]
        for r in ev_repo._records
        if isinstance(r.get("decision_trace"), dict)
        and r["decision_trace"].get("trace_id") == trace.trace_id
    ]
    assert len(matches) == 1
 
    # Zero matches -> None (never fabricated).
    assert ev_repo.get_decision_trace("no-such-artifact-id") is None
    trace_id_service.clear()
 
 
# --------------------------------------------------------------------------- #
# T6 — lifecycle_trace_id is NOT used as a selector (1:N)
# --------------------------------------------------------------------------- #
def test_t6_lifecycle_trace_id_is_not_a_selector():
    ev_repo = EVRepository()
 
    live_id = _start_live_cycle()
    engine = EVEngine(repository=ev_repo)
    ev_a = engine.compute_ev(_ev_payload("opp-T6A"))
    ev_b = engine.compute_ev(_ev_payload("opp-T6B"))
 
    # Same live lifecycle -> SAME lifecycle_trace_id, but DISTINCT artifacts.
    assert ev_a.decision_trace.lifecycle_trace_id == live_id
    assert ev_b.decision_trace.lifecycle_trace_id == live_id
    assert ev_a.decision_trace.trace_id != ev_b.decision_trace.trace_id
 
    # Resolution by artifact id is unambiguous for BOTH.
    a = ev_repo.get_decision_trace(ev_a.decision_trace.trace_id)
    b = ev_repo.get_decision_trace(ev_b.decision_trace.trace_id)
    assert a["trace_id"] == ev_a.decision_trace.trace_id
    assert b["trace_id"] == ev_b.decision_trace.trace_id
    assert a["trace_id"] != b["trace_id"]
    trace_id_service.clear()
 
 
# --------------------------------------------------------------------------- #
# T7 — Missing reference never fabricates
# --------------------------------------------------------------------------- #
def test_t7_missing_reference_never_fabricates(tmp_path):
    pred_repo = PredictionRepository(storage_path=str(tmp_path / "predictions.json"))
    outcome_repo = OutcomeRepository()
    ev_repo = EVRepository()
 
    live_id = _start_live_cycle()
    # A real DecisionTrace exists in the repo, but the prediction does NOT
    # reference it (missing reference).
    trace, _ = _produce_decision(ev_repo, "opp-T7")
 
    lifecycle = PredictionLifecycleManager(repository=pred_repo, event_bus=None)
    _create_authoritative_prediction(lifecycle, "pred-T7", live_id, "exec-T7", None)
 
    bus = EventBus()
    runtime = _build_runtime(bus, lifecycle, outcome_repo, ev_repo)
    bus.publish_sync(
        "PREDICTION_EVALUATED_EVENT",
        _evaluated_event("pred-T7", live_id, "exec-T7", None),
    )
 
    rows = [r for r in outcome_repo.list_dataset() if r.get("prediction_id") == "pred-T7"]
    assert len(rows) == 1
    row = rows[0]
    assert row["decision_trace_id"] is None
    assert row["decision_reference"] == "INCOMPLETE"
    assert row["resolved_decision_trace"] is None  # never fabricated
    trace_id_service.clear()
 
 
def test_t7b_present_but_unresolved_reference_not_fabricated(tmp_path):
    """Reference present but 0 artifacts -> UNRESOLVED, no fabricated trace."""
    pred_repo = PredictionRepository(storage_path=str(tmp_path / "predictions.json"))
    outcome_repo = OutcomeRepository()
    ev_repo = EVRepository()  # empty: nothing resolves "opp-T7B"
 
    live_id = _start_live_cycle()
    lifecycle = PredictionLifecycleManager(repository=pred_repo, event_bus=None)
    _create_authoritative_prediction(lifecycle, "pred-T7B", live_id, "exec-T7B", "opp-T7B")
 
    bus = EventBus()
    runtime = _build_runtime(bus, lifecycle, outcome_repo, ev_repo)
    bus.publish_sync(
        "PREDICTION_EVALUATED_EVENT",
        _evaluated_event("pred-T7B", live_id, "exec-T7B", "opp-T7B"),
    )
 
    rows = [r for r in outcome_repo.list_dataset() if r.get("prediction_id") == "pred-T7B"]
    assert len(rows) == 1
    assert rows[0]["decision_trace_id"] == "opp-T7B"
    assert rows[0]["decision_reference"] == "UNRESOLVED"
    assert rows[0]["resolved_decision_trace"] is None
    trace_id_service.clear()
 
 
# --------------------------------------------------------------------------- #
# T8 — Multiple matches fail deterministically (integrity failure)
# --------------------------------------------------------------------------- #
def test_t8_multiple_matches_fail_deterministically():
    ev_repo = EVRepository()
    ev_repo.save({"opportunity_id": "opp-X", "decision_trace": {"trace_id": "dup-artifact"}})
    ev_repo.save({"opportunity_id": "opp-Y", "decision_trace": {"trace_id": "dup-artifact"}})
 
    # Resolver raises (integrity failure) — never selects arbitrarily.
    with pytest.raises(RuntimeError):
        ev_repo.get_decision_trace("dup-artifact")
 
    # Builder propagates the failure deterministically.
    builder = LearningDatasetBuilder(resolver=ev_repo.get_decision_trace)
    with pytest.raises(RuntimeError):
        builder.build(
            {"prediction_id": "p", "decision_trace_id": "dup-artifact"},
            {"outcome": "WIN"},
        )
 
 
def test_t8b_ambiguous_reference_never_persists_a_row(tmp_path):
    """A runtime row with an ambiguous reference is NOT persisted."""
    pred_repo = PredictionRepository(storage_path=str(tmp_path / "predictions.json"))
    outcome_repo = OutcomeRepository()
    ev_repo = EVRepository()
    ev_repo.save({"opportunity_id": "opp-X", "decision_trace": {"trace_id": "ambig-artifact"}})
    ev_repo.save({"opportunity_id": "opp-Y", "decision_trace": {"trace_id": "ambig-artifact"}})
 
    live_id = _start_live_cycle()
    lifecycle = PredictionLifecycleManager(repository=pred_repo, event_bus=None)
    _create_authoritative_prediction(
        lifecycle, "pred-T8B", live_id, "exec-T8B", "ambig-artifact"
    )
 
    bus = EventBus()
    runtime = _build_runtime(bus, lifecycle, outcome_repo, ev_repo)
    bus.publish_sync(
        "PREDICTION_EVALUATED_EVENT",
        _evaluated_event("pred-T8B", live_id, "exec-T8B", "ambig-artifact"),
    )
 
    rows = [r for r in outcome_repo.list_dataset() if r.get("prediction_id") == "pred-T8B"]
    assert len(rows) == 0, "Ambiguous reference must NOT produce a dataset row"
    trace_id_service.clear()
 
 
# --------------------------------------------------------------------------- #
# T9 — DecisionTrace remains immutable
# --------------------------------------------------------------------------- #
def test_t9_decision_trace_is_immutable():
    ev_repo = EVRepository()
    trace, _ = _produce_decision(ev_repo, "opp-T9")
    assert dataclasses.is_dataclass(trace)
    assert type(trace).__dataclass_params__.frozen is True
    with pytest.raises(AttributeError):
        trace.decision_state = "REJECT"  # type: ignore[misc]
    trace_id_service.clear()
 
 
# --------------------------------------------------------------------------- #
# T10 — EVEngine remains sole producer
# --------------------------------------------------------------------------- #
def test_t10_ev_engine_remains_sole_producer():
    ev_repo = EVRepository()
    trace, _ = _produce_decision(ev_repo, "opp-T10")
    # The artifact is only produced through EVEngine.compute_ev.
    assert isinstance(trace, DecisionTrace)
    assert trace.opportunity_id == "opp-T10"
    trace_id_service.clear()
 
 
# --------------------------------------------------------------------------- #
# T11 — execution_identity != lifecycle trace
# --------------------------------------------------------------------------- #
def test_t11_execution_identity_distinct_from_lifecycle_trace(tmp_path):
    pred_repo = PredictionRepository(storage_path=str(tmp_path / "predictions.json"))
    lifecycle = PredictionLifecycleManager(repository=pred_repo, event_bus=None)
 
    live_id = _start_live_cycle()
    trace, _ = _produce_decision(EVRepository(), "opp-T11")
 
    pred = _create_authoritative_prediction(
        lifecycle, "pred-T11", live_id, "exec-T11", trace.trace_id
    )
    assert pred["trace_id"] == live_id
    assert pred["execution_identity"] == "exec-T11"
    assert pred["execution_identity"] != pred["trace_id"]
    trace_id_service.clear()
 
 
# --------------------------------------------------------------------------- #
# T12 — prediction_id != decision_trace_id
# --------------------------------------------------------------------------- #
def test_t12_prediction_id_distinct_from_decision_trace_id(tmp_path):
    pred_repo = PredictionRepository(storage_path=str(tmp_path / "predictions.json"))
    lifecycle = PredictionLifecycleManager(repository=pred_repo, event_bus=None)
 
    live_id = _start_live_cycle()
    trace, _ = _produce_decision(EVRepository(), "opp-T12")
 
    pred = _create_authoritative_prediction(
        lifecycle, "pred-T12", live_id, "exec-T12", trace.trace_id
    )
    assert pred["prediction_id"] != pred["decision_trace_id"]
    assert pred["decision_trace_id"] == trace.trace_id
    trace_id_service.clear()
 
 
# --------------------------------------------------------------------------- #
# T13 — Learning consumes authoritative DecisionTrace
# --------------------------------------------------------------------------- #
def test_t13_learning_consumes_authoritative_decision_trace(tmp_path):
    pred_repo = PredictionRepository(storage_path=str(tmp_path / "predictions.json"))
    outcome_repo = OutcomeRepository()
    ev_repo = EVRepository()
 
    live_id = _start_live_cycle()
    trace, _ = _produce_decision(ev_repo, "opp-T13")
 
    lifecycle = PredictionLifecycleManager(repository=pred_repo, event_bus=None)
    _create_authoritative_prediction(lifecycle, "pred-T13", live_id, "exec-T13", trace.trace_id)
 
    bus = EventBus()
    runtime = _build_runtime(bus, lifecycle, outcome_repo, ev_repo)
    bus.publish_sync(
        "PREDICTION_EVALUATED_EVENT",
        _evaluated_event("pred-T13", live_id, "exec-T13", trace.trace_id),
    )
 
    rows = [r for r in outcome_repo.list_dataset() if r.get("prediction_id") == "pred-T13"]
    assert len(rows) == 1
    row = rows[0]
    # The row embeds the exact persisted DecisionTrace artifact.
    resolved = row["resolved_decision_trace"]
    assert isinstance(resolved, dict)
    assert resolved["trace_id"] == trace.trace_id
    assert resolved["opportunity_id"] == trace.opportunity_id
    assert resolved["decision_state"] == trace.decision_state
    trace_id_service.clear()
 
 
# --------------------------------------------------------------------------- #
# T14 — No DecisionTrace reconstruction
# --------------------------------------------------------------------------- #
def test_t14_no_decision_trace_reconstruction(tmp_path):
    pred_repo = PredictionRepository(storage_path=str(tmp_path / "predictions.json"))
    outcome_repo = OutcomeRepository()
    ev_repo = EVRepository()
 
    live_id = _start_live_cycle()
    # A real DecisionTrace exists but the prediction does NOT reference it.
    trace, _ = _produce_decision(ev_repo, "opp-T14")
 
    lifecycle = PredictionLifecycleManager(repository=pred_repo, event_bus=None)
    _create_authoritative_prediction(lifecycle, "pred-T14", live_id, "exec-T14", None)
 
    bus = EventBus()
    runtime = _build_runtime(bus, lifecycle, outcome_repo, ev_repo)
    bus.publish_sync(
        "PREDICTION_EVALUATED_EVENT",
        _evaluated_event("pred-T14", live_id, "exec-T14", None),
    )
 
    rows = [r for r in outcome_repo.list_dataset() if r.get("prediction_id") == "pred-T14"]
    assert len(rows) == 1
    row = rows[0]
    # No fabricated trace: no resolved artifact, no decision fields invented.
    assert row["resolved_decision_trace"] is None
    assert row["decision_reference"] == "INCOMPLETE"
    assert "decision_state" not in row or row.get("decision_state") is None
    trace_id_service.clear()
 
 
# --------------------------------------------------------------------------- #
# T15 — Duplicate events remain idempotent
# --------------------------------------------------------------------------- #
def test_t15_duplicate_events_idempotent(tmp_path):
    pred_repo = PredictionRepository(storage_path=str(tmp_path / "predictions.json"))
    outcome_repo = OutcomeRepository()
    ev_repo = EVRepository()
 
    live_id = _start_live_cycle()
    trace, _ = _produce_decision(ev_repo, "opp-T15")
 
    lifecycle = PredictionLifecycleManager(repository=pred_repo, event_bus=None)
    _create_authoritative_prediction(lifecycle, "pred-T15", live_id, "exec-T15", trace.trace_id)
 
    bus = EventBus()
    runtime = _build_runtime(bus, lifecycle, outcome_repo, ev_repo)
    event = _evaluated_event("pred-T15", live_id, "exec-T15", trace.trace_id)
 
    bus.publish_sync("PREDICTION_EVALUATED_EVENT", dict(event))
    bus.publish_sync("PREDICTION_EVALUATED_EVENT", dict(event))
 
    rows = [r for r in outcome_repo.list_dataset() if r.get("prediction_id") == "pred-T15"]
    assert len(rows) == 1, f"Expected 1 row after duplicate event, got {len(rows)}"
    assert rows[0]["decision_trace_id"] == trace.trace_id
    assert pred_repo.get_prediction("pred-T15").get("learning_status") == "LEARNED"
    trace_id_service.clear()
 
 
# --------------------------------------------------------------------------- #
# T16 — Restart / replay preserves lineage
# --------------------------------------------------------------------------- #
def test_t16_restart_replay_preserves_lineage(tmp_path):
    pred_repo = PredictionRepository(storage_path=str(tmp_path / "predictions.json"))
    outcome_repo = OutcomeRepository()
    ev_repo = EVRepository()
 
    live_id = _start_live_cycle()
    trace, _ = _produce_decision(ev_repo, "opp-T16")
 
    lifecycle = PredictionLifecycleManager(repository=pred_repo, event_bus=None)
    _create_authoritative_prediction(lifecycle, "pred-T16", live_id, "exec-T16", trace.trace_id)
 
    # ---- First runtime instance ----
    bus1 = EventBus()
    runtime1 = _build_runtime(bus1, lifecycle, outcome_repo, ev_repo)
    bus1.publish_sync(
        "PREDICTION_EVALUATED_EVENT",
        _evaluated_event("pred-T16", live_id, "exec-T16", trace.trace_id),
    )
    assert len([r for r in outcome_repo.list_dataset() if r.get("prediction_id") == "pred-T16"]) == 1
 
    # ---- Simulate process recreation ----
    bus2 = EventBus()
    runtime2 = _build_runtime(bus2, lifecycle, outcome_repo, ev_repo)
    assert runtime2._built_prediction_ids == set()
    bus2.publish_sync(
        "PREDICTION_EVALUATED_EVENT",
        _evaluated_event("pred-T16", live_id, "exec-T16", trace.trace_id),
    )
 
    rows = [r for r in outcome_repo.list_dataset() if r.get("prediction_id") == "pred-T16"]
    assert len(rows) == 1, "Restart/replay created a duplicate dataset row"
    assert rows[0]["decision_trace_id"] == trace.trace_id
    assert rows[0]["decision_reference"] == "OK"
    trace_id_service.clear()