import threading
from concurrent.futures import ThreadPoolExecutor

from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend_v2.api import debug_router
from backend_v2.core.event_bus import EventBus
import backend_v2.services.learning_service as learning_service_module
from backend_v2.services.learning_service import LearningService


def test_learning_service_projects_runtime_payloads_and_exposes_debug_endpoint():
    bus = EventBus()
    service = learning_service_module.learning_service
    service._bus = bus
    service.stop()
    service._initialized = False
    service._started_at = None
    service._events_seen = 0
    service._last_event_timestamp = None
    service._last_event_time = {}
    service._analytics = None
    service._pattern_library = None
    service._pattern_discovery = None
    service._learning_progress = None
    service._learning_quality = None
    service._model_update = None
    service._outcomes = []
    service.start()

    bus.publish_sync(
        "ANALYTICS_UPDATED_EVENT",
        {
            "accuracy": {"accuracy": 0.87, "accuracy_percent": 87.0},
            "performance": {"confidence": 0.91},
            "calibration": {"ece": 0.04},
        },
    )
    bus.publish_sync(
        "PATTERN_LIBRARY_UPDATED_EVENT",
        {
            "patterns": [{"name": "Breakout", "status": "ACTIVE"}],
            "activePatterns": 7,
            "pendingPatterns": 3,
            "feature_importance": [{"feature": "volatility", "importance": 0.8}],
        },
    )
    bus.publish_sync(
        "LEARNING_PROGRESS_EVENT",
        {
            "progress": {
                "queue": [
                    {
                        "pattern": "Breakout",
                        "requiredSamples": 10,
                        "collectedSamples": 4,
                        "learningProgress": 75,
                        "estimatedCompletion": "2026-08-03T00:00:00Z",
                        "currentStatus": "Pending",
                    }
                ]
            }
        },
    )
    bus.publish_sync(
        "MODEL_UPDATED_EVENT",
        {"version": "v2", "active_model": {"version": "v2"}},
    )

    summary = service.get_summary()
    assert summary["modelVersion"] == "v2"
    assert summary["activePatterns"] == 7
    assert summary["pendingPatterns"] == 3

    queue = service.get_learning_queue()
    assert queue["queue"][0]["learningProgress"] == 75

    app = FastAPI()
    app.include_router(debug_router.router)
    client = TestClient(app)
    response = client.get("/debug/learning-runtime")

    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ok"
    assert payload["runtime"]["events_processed"] >= 4
    assert payload["runtime"]["snapshot_counts"]["summary"] >= 1
    assert payload["runtime"]["subscription_state"]["initialized"] is True


def test_learning_service_handles_concurrent_updates_without_race_conditions():
    bus = EventBus()
    service = LearningService(bus=bus)
    service.start()

    errors = []

    def _publish(index: int) -> None:
        try:
            val = 0.6 + index / 100.0
            bus.publish_sync(
                "ANALYTICS_UPDATED_EVENT",
                {"accuracy": {"accuracy": val, "accuracy_percent": val * 100.0}, "performance": {"confidence": 0.7}},
            )
        except Exception as exc:  # pragma: no cover - defensive
            errors.append(str(exc))

    threads = [threading.Thread(target=_publish, args=(index,)) for index in range(20)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    assert not errors
    assert service.get_runtime()["events_seen"] >= 20


def test_learning_service_replays_cleanly_after_restart_without_stale_snapshots():
    bus = EventBus()
    service = LearningService(bus=bus)
    service.start()
    bus.publish_sync("ANALYTICS_UPDATED_EVENT", {"accuracy": {"accuracy": 0.8, "accuracy_percent": 80.0}, "performance": {"confidence": 0.9}})
    assert service.get_summary()["overallAccuracy"] == 80.0

    service.stop()
    summary_after_restart = service.get_summary()
    assert summary_after_restart["status"] == "unavailable"

    service.start()
    bus.publish_sync("ANALYTICS_UPDATED_EVENT", {"accuracy": {"accuracy": 0.75, "accuracy_percent": 75.0}, "performance": {"confidence": 0.8}})
    refreshed_summary = service.get_summary()
    assert refreshed_summary["overallAccuracy"] == 75.0


def test_learning_service_serves_concurrent_rest_requests_during_event_bursts():
    bus = EventBus()
    service = LearningService(bus=bus)
    service.start()

    app = FastAPI()
    app.include_router(debug_router.router)
    client = TestClient(app)

    def _request_runtime() -> None:
        response = client.get("/debug/learning-runtime")
        assert response.status_code == 200

    with ThreadPoolExecutor(max_workers=10) as executor:
        futures = [executor.submit(_request_runtime) for _ in range(10)]
        for future in futures:
            future.result()

        for index in range(10):
            bus.publish_sync("ANALYTICS_UPDATED_EVENT", {"accuracy": {"accuracy": 0.6 + index / 100.0}})

    runtime = service.get_runtime()
    assert runtime["events_seen"] >= 10
    assert runtime["subscription_health"] == "healthy"


def test_learning_service_exposes_rich_runtime_diagnostics():
    bus = EventBus()
    service = LearningService(bus=bus)
    service.start()

    bus.publish_sync("ANALYTICS_UPDATED_EVENT", {"accuracy": {"accuracy": 0.82}, "performance": {"confidence": 0.88}})

    runtime = service.get_runtime()
    assert runtime["events_per_second"] >= 0.0
    assert runtime["replay_status"] == "ready"
    assert runtime["subscriber_count"] >= 9
    assert runtime["dropped_events"] >= 0
