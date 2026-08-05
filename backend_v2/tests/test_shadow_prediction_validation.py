from __future__ import annotations

from datetime import datetime, timedelta
from pathlib import Path

from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend_v2.api.shadow_dashboard_router import router as shadow_router
from backend_v2.core.event_bus import EventBus
from backend_v2.layer10_outcomes.prediction_lifecycle_manager import PredictionLifecycleManager
from backend_v2.layer10_outcomes.shadow_report_generator import ShadowReportGenerator
from backend_v2.storage.prediction_repository import PredictionRepository


def test_prediction_lifecycle_manager_transitions_and_emits_events(tmp_path: Path) -> None:
    repo = PredictionRepository(storage_path=str(tmp_path / "predictions.json"))
    bus = EventBus()
    published: list[tuple[str, dict]] = []
    bus.subscribe("PREDICTION_CREATED_EVENT", lambda payload: published.append(("created", payload)))
    bus.subscribe("PREDICTION_ACTIVATED_EVENT", lambda payload: published.append(("activated", payload)))
    bus.subscribe("PREDICTION_EVALUATED_EVENT", lambda payload: published.append(("evaluated", payload)))

    manager = PredictionLifecycleManager(repository=repo, event_bus=bus)
    prediction = manager.create_prediction(
        {
            "symbol": "NIFTY",
            "strategy": "momentum",
            "market_regime": "TREND_UP",
            "scanner_source": "momentum_burst",
            "probability": 0.78,
            "confidence": 0.82,
            "entry_price": 22000.0,
            "target_price": 22300.0,
            "stop_loss": 21800.0,
            "prediction_horizon": 15,
            "created_at": (datetime.utcnow() - timedelta(minutes=1)).isoformat(),
        }
    )

    assert prediction["state"] == "CREATED"
    manager.transition_state(prediction["prediction_id"], "ACTIVE")
    manager.transition_state(prediction["prediction_id"], "WAITING_FOR_EVALUATION")
    manager.transition_state(prediction["prediction_id"], "EVALUATED")

    stored = repo.get_prediction(prediction["prediction_id"])
    assert stored is not None
    assert stored["state"] == "EVALUATED"
    assert any(event[0] == "created" for event in published)
    assert any(event[0] == "activated" for event in published)
    assert any(event[0] == "evaluated" for event in published)


def test_outcome_evaluation_runs_after_fifteen_minutes(tmp_path: Path) -> None:
    repo = PredictionRepository(storage_path=str(tmp_path / "predictions2.json"))
    bus = EventBus()
    manager = PredictionLifecycleManager(repository=repo, event_bus=bus)
    prediction = manager.create_prediction(
        {
            "symbol": "BANKNIFTY",
            "strategy": "reversion",
            "market_regime": "RANGE",
            "scanner_source": "volatility",
            "probability": 0.65,
            "confidence": 0.7,
            "entry_price": 48000.0,
            "target_price": 48500.0,
            "stop_loss": 47600.0,
            "prediction_horizon": 15,
            "created_at": (datetime.utcnow() - timedelta(minutes=16)).isoformat(),
        }
    )

    manager.transition_state(prediction["prediction_id"], "ACTIVE")
    manager.transition_state(prediction["prediction_id"], "WAITING_FOR_EVALUATION")

    evaluator = manager.outcome_evaluator
    evaluation = evaluator.evaluate_pending_predictions(now=datetime.utcnow())

    assert evaluation["evaluated_count"] == 1
    stored = repo.get_prediction(prediction["prediction_id"])
    assert stored is not None
    assert stored["state"] == "EVALUATED"
    assert stored["evaluation_result"]["direction_correct"] is not None


def test_prediction_repository_supports_recovery_and_queries(tmp_path: Path) -> None:
    storage_path = tmp_path / "predictions3.json"
    repo = PredictionRepository(storage_path=str(storage_path))
    repo.create_prediction(
        {
            "prediction_id": "p1",
            "state": "LEARNED",
            "symbol": "NIFTY",
            "strategy": "momentum",
            "market_regime": "TREND_UP",
            "confidence": 0.9,
            "probability": 0.8,
            "created_at": datetime.utcnow().isoformat(),
            "evaluation_result": {"outcome": "WIN", "pnl_pct": 1.2},
        }
    )
    repo.create_prediction(
        {
            "prediction_id": "p2",
            "state": "EVALUATED",
            "symbol": "BANKNIFTY",
            "strategy": "reversion",
            "market_regime": "RANGE",
            "confidence": 0.6,
            "probability": 0.55,
            "created_at": datetime.utcnow().isoformat(),
            "evaluation_result": {"outcome": "LOSS", "pnl_pct": -0.8},
        }
    )

    recovered = PredictionRepository(storage_path=str(storage_path))
    assert recovered.get_prediction("p1") is not None
    assert recovered.get_predictions_by_strategy("momentum") == [recovered.get_prediction("p1")]
    assert recovered.get_predictions_by_regime("RANGE") == [recovered.get_prediction("p2")]
    assert recovered.get_predictions_by_outcome("LOSS") == [recovered.get_prediction("p2")]


def test_shadow_report_generator_emits_json_csv_and_markdown(tmp_path: Path) -> None:
    repo = PredictionRepository(storage_path=str(tmp_path / "predictions4.json"))
    report_generator = ShadowReportGenerator(repository=repo)
    report_generator.repository.create_prediction(
        {
            "prediction_id": "p1",
            "state": "EVALUATED",
            "symbol": "NIFTY",
            "strategy": "momentum",
            "market_regime": "TREND_UP",
            "confidence": 0.9,
            "probability": 0.8,
            "created_at": datetime.utcnow().isoformat(),
            "evaluation_result": {"outcome": "WIN", "pnl_pct": 1.2, "holding_time_minutes": 15},
        }
    )
    report = report_generator.generate_report(trading_date="2026-07-04")

    assert report["trading_date"] == "2026-07-04"
    assert report["total_predictions"] == 1
    assert report["wins"] == 1
    assert report["json_path"].endswith(".json")
    assert report["csv_path"].endswith(".csv")
    assert report["markdown_path"].endswith(".md")


def test_shadow_dashboard_api_exposes_shadow_metrics() -> None:
    app = FastAPI()
    app.include_router(shadow_router, prefix="/api/v1")
    client = TestClient(app)

    response = client.get("/api/v1/shadow/dashboard")
    assert response.status_code == 200
    payload = response.json()
    assert payload["active_predictions"] >= 0
    assert payload["accuracy"] >= 0.0
    assert payload["strategy_leaderboard"]
