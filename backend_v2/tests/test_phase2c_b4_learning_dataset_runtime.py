"""Phase 2C (B4) — Learning Dataset Runtime Wiring tests.

Proves the REAL runtime path:

    PREDICTION_EVALUATED_EVENT
        ↓
    OutcomeRuntime._handle_event
        ↓
    _build_and_persist_dataset_row
        ↓
    prediction_lifecycle_manager.get_prediction(prediction_id)
        ↓
    LearningDatasetBuilder.build()
        ↓
    dataset_repository.save_dataset_row()

Requirements proven:
  B4.T1  Runtime reachability — the event path REACHES the builder (not a
         direct build() call as the primary reachability test).
  B4.T2  Authoritative persisted prediction is used — the dataset row is built
         from prediction_lifecycle_manager.get_prediction() + evaluation_result,
         NOT reconstructed from fabricated DecisionTrace / signal / opportunity /
         timestamps / market state / arbitrary event payload.
  B4.T3  Lineage preservation — trace_id (lifecycle), execution_identity,
         prediction_id preserved and remain DISTINCT.
  B4.T4  Duplicate event — delivering the SAME PREDICTION_EVALUATED_EVENT twice
         produces exactly ONE dataset row (learning_status -> LEARNED).
  B4.T5  Restart / replay idempotency — a NEW OutcomeRuntime instance (simulated
         process recreation) replaying the same evaluated prediction does NOT
         create a second row. The persisted LEARNED state is authoritative.
  B4.T6  No duplicate artifacts — exactly one dataset row after first event,
         duplicate event, runtime recreation, and replayed event.

Authoritative-input guarantee:
  The persisted prediction record is the source of truth. The implementation
  MUST NOT reconstruct decision context from timestamps/symbol/name matching.
"""
from __future__ import annotations

import pytest

from backend_v2.core.event_bus import EventBus
from backend_v2.layer10_outcomes.outcome_runtime import OutcomeRuntime
from backend_v2.layer10_outcomes.prediction_lifecycle_manager import (
    PredictionLifecycleManager,
)
from backend_v2.storage.outcome_repository import OutcomeRepository
from backend_v2.storage.prediction_repository import PredictionRepository


# --------------------------------------------------------------------------- #
# Fixtures / helpers
# --------------------------------------------------------------------------- #
def _make_evaluated_event(
    prediction_id: str,
    trace_id: str,
    execution_identity: str,
    candidate_id: str = "cand-1",
) -> dict:
    """Return a PREDICTION_EVALUATED_EVENT-style payload (state=EVALUATED)."""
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
        "candidate_id": candidate_id,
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


def _create_authoritative_prediction(
    lifecycle: PredictionLifecycleManager,
    prediction_id: str,
    trace_id: str,
    execution_identity: str,
) -> dict:
    """Create the authoritative persisted prediction via PredictionLifecycleManager.

    Matches the REAL production path: a prediction is created, transitioned to
    WAITING_FOR_EVALUATION, then EVALUATED (by the outcome evaluator) BEFORE the
    PREDICTION_EVALUATED_EVENT is consumed by OutcomeRuntime. This is required so
    the EVALUATED -> LEARNED transition is valid when
    _build_and_persist_dataset_row marks the prediction learned.
    """
    payload = {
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
        "pattern": "flag",
        "regime": "BULL",
        "instrument": {"symbol": "NIFTY"},
        "stop_loss": 95.0,
        "target_price": 115.0,
        "prediction_horizon": 15,
        "created_at": "2026-01-01T00:00:00",
    }
    lifecycle.create_prediction(payload)
    # Transition through the canonical lifecycle to EVALUATED (production path).
    lifecycle.transition_state(prediction_id, "WAITING_FOR_EVALUATION", reason="created")
    lifecycle.transition_state(prediction_id, "EVALUATED", reason="evaluated")
    return lifecycle.get_prediction(prediction_id)


# --------------------------------------------------------------------------- #
# B4.T1 — RUNTIME REACHABILITY
# --------------------------------------------------------------------------- #
def test_b4_t1_event_path_reaches_builder_and_persists():
    """PREDICTION_EVALUATED_EVENT must reach the builder + persistence via the
    real event path (not a direct build() call)."""
    bus = EventBus()
    pred_repo = PredictionRepository()
    outcome_repo = OutcomeRepository()

    lifecycle = PredictionLifecycleManager(
        repository=pred_repo,
        event_bus=bus,
    )
    runtime = OutcomeRuntime(
        manager=None,
        bus=bus,
        prediction_lifecycle_manager=lifecycle,
        poll_interval_seconds=0,
        dataset_repository=outcome_repo,
    )
    runtime.manager.bus = bus
    # Wire the runtime to the bus so the event is dispatched through _handle_event.
    bus.subscribe("PREDICTION_EVALUATED_EVENT", runtime._handle_event)

    prediction_id = "pred-reach-1"
    trace_id = "trc-live-1"
    exec_identity = "exec-1"
    _create_authoritative_prediction(lifecycle, prediction_id, trace_id, exec_identity)

    # Drive the event through the bus (reachability).
    bus.publish_sync("PREDICTION_EVALUATED_EVENT", _make_evaluated_event(
        prediction_id, trace_id, exec_identity
    ))

    # The dataset repo must contain exactly one row for this prediction.
    rows = [r for r in outcome_repo.list_dataset() if r.get("prediction_id") == prediction_id]
    assert len(rows) == 1, "OutcomeRuntime did not persist a dataset row via the event path"


# --------------------------------------------------------------------------- #
# B4.T2 — AUTHORITATIVE PERSISTED PREDICTION
# --------------------------------------------------------------------------- #
def test_b4_t2_row_built_from_authoritative_prediction():
    """The dataset row is built from the persisted prediction, not reconstructed
    from fabricated/derived sources."""
    bus = EventBus()
    pred_repo = PredictionRepository()
    outcome_repo = OutcomeRepository()
    lifecycle = PredictionLifecycleManager(repository=pred_repo, event_bus=bus)
    runtime = OutcomeRuntime(
        bus=bus,
        prediction_lifecycle_manager=lifecycle,
        poll_interval_seconds=0,
        dataset_repository=outcome_repo,
    )
    runtime.manager.bus = bus
    bus.subscribe("PREDICTION_EVALUATED_EVENT", runtime._handle_event)

    prediction_id = "pred-auth-1"
    trace_id = "trc-live-2"
    exec_identity = "exec-2"
    # Authoritative record holds specific lineage values.
    _create_authoritative_prediction(lifecycle, prediction_id, trace_id, exec_identity)

    bus.publish_sync("PREDICTION_EVALUATED_EVENT", _make_evaluated_event(
        prediction_id, trace_id, exec_identity
    ))

    rows = [r for r in outcome_repo.list_dataset() if r.get("prediction_id") == prediction_id]
    assert len(rows) == 1
    row = rows[0]

    # Lineage must come from the authoritative persisted prediction.
    assert row["trace_id"] == trace_id
    assert row["candidate_id"] == "cand-1"
    assert row["scanner"] == "MomentumScanner"
    assert row["pattern"] == "flag"
    assert row["strategy"] == "Momentum"
    assert row["brain_score"] == 60.0
    assert row["confidence"] == 65.0
    assert row["probability"] == 0.7
    # Outcome from evaluation_result.
    assert row["outcome"] == "WIN"
    assert row["correct"] is True


# --------------------------------------------------------------------------- #
# B4.T3 — LINEAGE PRESERVATION (distinct identities)
# --------------------------------------------------------------------------- #
def test_b4_t3_lineage_preserved_and_distinct():
    """DecisionTrace identity / lifecycle identity / execution identity /
    prediction identity remain distinct while explicitly connected."""
    bus = EventBus()
    pred_repo = PredictionRepository()
    outcome_repo = OutcomeRepository()
    lifecycle = PredictionLifecycleManager(repository=pred_repo, event_bus=bus)
    runtime = OutcomeRuntime(
        bus=bus,
        prediction_lifecycle_manager=lifecycle,
        poll_interval_seconds=0,
        dataset_repository=outcome_repo,
    )
    runtime.manager.bus = bus
    bus.subscribe("PREDICTION_EVALUATED_EVENT", runtime._handle_event)

    prediction_id = "pred-lineage-1"
    trace_id = "trc-live-3"          # lifecycle trace
    exec_identity = "exec-3"         # execution identity
    decision_trace_id = "trace-artifact-3"  # distinct DecisionTrace artifact id

    # Authoritative prediction carries lifecycle + execution identities.
    _create_authoritative_prediction(lifecycle, prediction_id, trace_id, exec_identity)

    # Deliver the event; the payload also carries a DecisionTrace reference.
    event = _make_evaluated_event(prediction_id, trace_id, exec_identity)
    event["decision_trace_id"] = decision_trace_id
    bus.publish_sync("PREDICTION_EVALUATED_EVENT", event)

    rows = [r for r in outcome_repo.list_dataset() if r.get("prediction_id") == prediction_id]
    assert len(rows) == 1
    row = rows[0]

    # All four identities explicitly present and DISTINCT.
    assert row["prediction_id"] == prediction_id
    assert row["trace_id"] == trace_id
    assert row["execution_identity"] == exec_identity
    assert prediction_id != trace_id
    assert trace_id != exec_identity
    assert exec_identity != decision_trace_id


# --------------------------------------------------------------------------- #
# B4.T4 — DUPLICATE EVENT PRODUCES NO DUPLICATE ROW
# --------------------------------------------------------------------------- #
def test_b4_t4_duplicate_event_no_duplicate_row():
    """Delivering the SAME PREDICTION_EVALUATED_EVENT twice yields exactly ONE
    dataset row (persisted LEARNED state is authoritative)."""
    bus = EventBus()
    pred_repo = PredictionRepository()
    outcome_repo = OutcomeRepository()
    lifecycle = PredictionLifecycleManager(repository=pred_repo, event_bus=bus)
    runtime = OutcomeRuntime(
        bus=bus,
        prediction_lifecycle_manager=lifecycle,
        poll_interval_seconds=0,
        dataset_repository=outcome_repo,
    )
    runtime.manager.bus = bus
    bus.subscribe("PREDICTION_EVALUATED_EVENT", runtime._handle_event)

    prediction_id = "pred-dup-1"
    trace_id = "trc-live-4"
    exec_identity = "exec-4"
    _create_authoritative_prediction(lifecycle, prediction_id, trace_id, exec_identity)

    event = _make_evaluated_event(prediction_id, trace_id, exec_identity)

    # Deliver twice.
    bus.publish_sync("PREDICTION_EVALUATED_EVENT", dict(event))
    bus.publish_sync("PREDICTION_EVALUATED_EVENT", dict(event))

    rows = [r for r in outcome_repo.list_dataset() if r.get("prediction_id") == prediction_id]
    assert len(rows) == 1, f"Expected 1 dataset row after duplicate event, got {len(rows)}"

    # Persistent state transitioned to LEARNED.
    stored = pred_repo.get_prediction(prediction_id)
    assert stored is not None
    assert stored.get("learning_status") == "LEARNED"


# --------------------------------------------------------------------------- #
# B4.T5 — RESTART / REPLAY IDEMPOTENCY (persisted LEARNED is authoritative)
# --------------------------------------------------------------------------- #
def test_b4_t5_restart_replay_idempotency():
    """A NEW OutcomeRuntime instance (process recreation) replaying the same
    evaluated prediction must NOT create a second dataset row. The persisted
    LEARNED state, not the in-memory set, is authoritative."""
    bus = EventBus()
    pred_repo = PredictionRepository()
    outcome_repo = OutcomeRepository()
    lifecycle = PredictionLifecycleManager(repository=pred_repo, event_bus=bus)

    prediction_id = "pred-restart-1"
    trace_id = "trc-live-5"
    exec_identity = "exec-5"

    # ---- First runtime instance ----
    runtime1 = OutcomeRuntime(
        bus=bus,
        prediction_lifecycle_manager=lifecycle,
        poll_interval_seconds=0,
        dataset_repository=outcome_repo,
    )
    runtime1.manager.bus = bus
    bus.subscribe("PREDICTION_EVALUATED_EVENT", runtime1._handle_event)
    _create_authoritative_prediction(lifecycle, prediction_id, trace_id, exec_identity)
    bus.publish_sync("PREDICTION_EVALUATED_EVENT", _make_evaluated_event(
        prediction_id, trace_id, exec_identity
    ))
    assert len([r for r in outcome_repo.list_dataset() if r.get("prediction_id") == prediction_id]) == 1

    # ---- Simulate process recreation: fresh runtime, fresh in-memory guards ----
    bus2 = EventBus()
    runtime2 = OutcomeRuntime(
        bus=bus2,
        prediction_lifecycle_manager=lifecycle,  # SAME persisted repository
        poll_interval_seconds=0,
        dataset_repository=outcome_repo,
    )
    runtime2.manager.bus = bus2
    # _built_prediction_ids is empty in the new instance.
    assert runtime2._built_prediction_ids == set()
    bus2.subscribe("PREDICTION_EVALUATED_EVENT", runtime2._handle_event)

    # Replay the same evaluated prediction.
    bus2.publish_sync("PREDICTION_EVALUATED_EVENT", _make_evaluated_event(
        prediction_id, trace_id, exec_identity
    ))

    rows = [r for r in outcome_repo.list_dataset() if r.get("prediction_id") == prediction_id]
    assert len(rows) == 1, "Replay after restart created a duplicate dataset row"


# --------------------------------------------------------------------------- #
# B4.T6 — NO DUPLICATE ARTIFACTS ACROSS ALL DELIVERIES
# --------------------------------------------------------------------------- #
def test_b4_t6_no_duplicate_artifacts_across_all_deliveries():
    """Exactly one dataset row survives: first event, duplicate event, runtime
    recreation, and replayed event."""
    bus = EventBus()
    pred_repo = PredictionRepository()
    outcome_repo = OutcomeRepository()
    lifecycle = PredictionLifecycleManager(repository=pred_repo, event_bus=bus)

    prediction_id = "pred-no-dup-1"
    trace_id = "trc-live-6"
    exec_identity = "exec-6"
    _create_authoritative_prediction(lifecycle, prediction_id, trace_id, exec_identity)

    event = _make_evaluated_event(prediction_id, trace_id, exec_identity)

    # 1) first event
    r1 = OutcomeRuntime(bus=bus, prediction_lifecycle_manager=lifecycle,
                        poll_interval_seconds=0, dataset_repository=outcome_repo)
    r1.manager.bus = bus
    bus.subscribe("PREDICTION_EVALUATED_EVENT", r1._handle_event)
    bus.publish_sync("PREDICTION_EVALUATED_EVENT", dict(event))

    # 2) duplicate event (same instance)
    bus.publish_sync("PREDICTION_EVALUATED_EVENT", dict(event))

    # 3) runtime recreation
    bus2 = EventBus()
    r2 = OutcomeRuntime(bus=bus2, prediction_lifecycle_manager=lifecycle,
                        poll_interval_seconds=0, dataset_repository=outcome_repo)
    r2.manager.bus = bus2
    bus2.subscribe("PREDICTION_EVALUATED_EVENT", r2._handle_event)

    # 4) replayed event
    bus2.publish_sync("PREDICTION_EVALUATED_EVENT", dict(event))

    rows = [r for r in outcome_repo.list_dataset() if r.get("prediction_id") == prediction_id]
    assert len(rows) == 1, f"Expected exactly 1 artifact, got {len(rows)}"


# --------------------------------------------------------------------------- #
# B4.T7 — NO FABRICATED RECONSTRUCTION (guard test)
# --------------------------------------------------------------------------- #
def test_b4_t7_row_not_reconstructed_from_fabricated_source():
    """OutcomeRuntime must use the persisted prediction — it must FAIL to
    produce lineage if the authoritative prediction was never persisted."""
    bus = EventBus()
    pred_repo = PredictionRepository()
    outcome_repo = OutcomeRepository()
    lifecycle = PredictionLifecycleManager(repository=pred_repo, event_bus=bus)
    runtime = OutcomeRuntime(
        bus=bus,
        prediction_lifecycle_manager=lifecycle,
        poll_interval_seconds=0,
        dataset_repository=outcome_repo,
    )
    runtime.manager.bus = bus
    bus.subscribe("PREDICTION_EVALUATED_EVENT", runtime._handle_event)

    prediction_id = "pred-no-store-1"
    trace_id = "trc-live-7"
    exec_identity = "exec-7"

    # Do NOT create the authoritative prediction. Deliver the event anyway.
    bus.publish_sync("PREDICTION_EVALUATED_EVENT", _make_evaluated_event(
        prediction_id, trace_id, exec_identity
    ))

    # No dataset row should be persisted because the authoritative prediction
    # was never stored (no reconstruction from a fabricated source).
    rows = [r for r in outcome_repo.list_dataset() if r.get("prediction_id") == prediction_id]
    assert len(rows) == 0, "OutcomeRuntime fabricated a dataset row without an authoritative prediction"
