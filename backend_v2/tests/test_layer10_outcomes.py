import pytest

from backend_v2.core.dependency_container import DependencyContainer
from backend_v2.core.dependencies import set_dependency_container
from backend_v2.core.event_bus import EventBus
from backend_v2.core.lifecycle import LifecycleManager
from backend_v2.core.registry import ServiceRegistry
from backend_v2.layer0.health_manager import HealthManager
from backend_v2.layer10_outcomes.learning_dataset_builder import LearningDatasetBuilder
from backend_v2.layer10_outcomes.outcome_evaluator import OutcomeEvaluator
from backend_v2.layer10_outcomes.outcome_manager import OutcomeManager
from backend_v2.layer10_outcomes.outcome_runtime import OutcomeRuntime
from backend_v2.layer10_outcomes.outcome_tracker import OutcomeTracker
from backend_v2.layer10_outcomes.prediction_tracker import PredictionTracker
from backend_v2.storage.outcome_repository import OutcomeRepository


def test_outcome_tracker_records_payload():
    tracker = OutcomeTracker()
    payload = tracker.record({"prediction_id": "pred-1", "status": "executed"})
    assert payload["prediction_id"] == "pred-1"


def test_prediction_tracker_assigns_prediction_id():
    tracker = PredictionTracker()
    payload = tracker.track({"symbol": "NIFTY", "status": "watchlist"})
    assert payload["prediction_id"] == "pred-1"


def test_outcome_evaluator_computes_metrics():
    evaluator = OutcomeEvaluator()
    evaluation = evaluator.evaluate({"prediction_id": "pred-1", "probability": 0.7, "expected_direction": "UP"}, {"outcome": "UP", "probability": 0.8, "pnl": 25.0})
    assert evaluation["correct"] is True
    assert evaluation["direction_accuracy"] == 1.0


def test_learning_dataset_builder_builds_row():
    builder = LearningDatasetBuilder()
    row = builder.build({"prediction_id": "pred-1", "market_regime": "trend", "signal": "BUY"}, {"outcome": "UP", "pnl": 25.0, "correct": True, "direction_accuracy": 1.0})
    assert row["prediction_id"] == "pred-1"
    assert row["correct"] is True


def test_repository_persists_outcomes_and_dataset():
    repo = OutcomeRepository()
    repo.save_outcome({"prediction_id": "pred-1", "outcome": "UP"})
    repo.save_dataset_row({"prediction_id": "pred-1", "correct": True})
    repo.save_prediction_history({"prediction_id": "pred-1", "event": "executed"})
    assert len(repo.list_outcomes()) == 1
    assert len(repo.list_dataset()) == 1
    assert len(repo.list_history()) == 1


def test_runtime_subscribes_to_events():
    """OutcomeRuntime (Layer 10) is a FINAL lifecycle consumer.

    It subscribes ONLY to completed lifecycle events:
      - TRADE_EXECUTED_EVENT
      - POSITION_CLOSED_EVENT
      - PREDICTION_EVALUATED_EVENT
      - PredictionEvaluatedEvent

    It intentionally does NOT subscribe to PROBABILITY_UPDATED_EVENT, which is
    an INTERMEDIATE pipeline event. Its documented/intended handler is
    CurrentDecisionService._on_probability_updated / SignalManager.handle_probability,
    NOT the final outcome persistence layer. (See Phase 2C B6 remediation.)
    """
    runtime = OutcomeRuntime(manager=OutcomeManager(), bus=EventBus())
    runtime.initialize()
    subs = runtime.bus.subscribers or {}

    # Correct contract: OutcomeRuntime's actual final-lifecycle subscriptions.
    assert "TRADE_EXECUTED_EVENT" in subs
    assert "POSITION_CLOSED_EVENT" in subs
    assert "PREDICTION_EVALUATED_EVENT" in subs
    assert "PredictionEvaluatedEvent" in subs

    # Documented negative: OutcomeRuntime must NOT consume probability updates.
    assert "PROBABILITY_UPDATED_EVENT" not in subs


def test_dependency_container_providers():
    container = DependencyContainer()
    container.register("outcome_manager", OutcomeManager())
    container.register("outcome_runtime", OutcomeRuntime())
    set_dependency_container(container)

    from backend_v2.core.dependencies import get_outcome_manager, get_outcome_runtime

    assert get_outcome_manager() is container.resolve("outcome_manager")
    assert get_outcome_runtime() is container.resolve("outcome_runtime")


def test_lifecycle_initializes_layer10_services():
    lifecycle = LifecycleManager(
        health_manager=HealthManager(),
        service_registry=ServiceRegistry(),
        dependency_container=DependencyContainer(),
    )
    result = lifecycle.bootstrap()

    assert result["layer10"]["status"] == "READY"
    assert lifecycle.service_registry.has("outcome_manager")
    assert lifecycle.service_registry.has("outcome_runtime")
