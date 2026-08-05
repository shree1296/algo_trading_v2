import threading
from concurrent.futures import ThreadPoolExecutor

from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend_v2.core.event_bus import EventBus
from backend_v2.api import learning_router
from backend_v2.services.learning_service import LearningService


def _mount_learning_router_with_service(app: FastAPI, service: LearningService):
    # Monkeypatch router resolution helper to return our service instance
    learning_router._get_learning_service = lambda: service
    app.include_router(learning_router.router)


def test_learning_e2e_full_runtime_chain_updates_projection_and_endpoints():
    bus = EventBus()
    service = LearningService(bus=bus)
    # ensure clean state
    service.stop()
    service.start()

    # Publish a representative runtime chain of events
    bus.publish_sync(
        "ANALYTICS_UPDATED_EVENT",
        {
            "accuracy": {"accuracy": 0.91, "accuracy_percent": 91.0},
            "performance": {"confidence": 0.93},
            "calibration": {"ece": 0.03},
        },
    )

    bus.publish_sync(
        "PATTERN_LIBRARY_UPDATED_EVENT",
        {
            "patterns": [{"patternName": "Breakout", "status": "ACTIVE", "accuracy": 0.8, "confidence": 0.9}],
            "activePatterns": 5,
            "pendingPatterns": 2,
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
                        "requiredSamples": 20,
                        "collectedSamples": 5,
                        "learningProgress": 25,
                        "estimatedCompletion": "2026-08-04T00:00:00Z",
                        "currentStatus": "Collecting",
                    }
                ]
            }
        },
    )

    bus.publish_sync("MODEL_UPDATED_EVENT", {"version": "v3"})

    # Projection cache updated
    summary = service.get_summary()
    assert summary["modelVersion"] == "v3"
    assert summary["activePatterns"] == 5

    # Diagnostics reflect events and snapshot counts
    runtime = service.get_runtime()
    assert runtime["events_seen"] >= 4
    assert runtime["snapshot_counts"]["summary"] >= 1
    assert runtime["dropped_events"] >= 0

    # REST API endpoints via router should return authoritative mapped payloads
    app = FastAPI()
    _mount_learning_router_with_service(app, service)
    client = TestClient(app)

    resp = client.get("/learning/summary")
    assert resp.status_code == 200
    body = resp.json()
    assert body["modelVersion"] == "v3"
    assert body["activePatterns"] == 5

    resp = client.get("/learning/learning-queue")
    assert resp.status_code == 200
    queue = resp.json()
    assert queue["queue"][0]["learningProgress"] == 25

    resp = client.get("/learning/model-accuracy")
    assert resp.status_code == 200
    acc = resp.json()
    assert acc["overallAccuracy"] >= 0


def test_learning_e2e_concurrency_and_no_duplicate_subscriptions_and_restart_recovery():
    bus = EventBus()
    service = LearningService(bus=bus)

    # Capture subscriber counts before start
    before = sum(len(v) for v in bus.subscribers.values())

    # Start/stop cycles should not create duplicate subscriptions
    for _ in range(3):
        service.start()
        service.stop()

    after = sum(len(v) for v in bus.subscribers.values())
    assert before == after

    # Start service and verify concurrency safety
    service.start()

    errors = []

    def publish_many(idx: int):
        try:
            bus.publish_sync("ANALYTICS_UPDATED_EVENT", {"accuracy": {"accuracy": 0.5 + idx / 100.0, "accuracy_percent": (0.5 + idx / 100.0) * 100.0}})
        except Exception as e:
            errors.append(str(e))

    threads = [threading.Thread(target=publish_many, args=(i,)) for i in range(50)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    assert not errors
    assert service.get_runtime()["events_seen"] >= 50

    # Restart recovery: stop should clear state and subsequent start accepts new events
    service.stop()
    assert service.get_summary()["status"] == "unavailable"
    service.start()
    bus.publish_sync("ANALYTICS_UPDATED_EVENT", {"accuracy": {"accuracy": 0.66, "accuracy_percent": 66.0}})
    assert service.get_summary()["overallAccuracy"] == 66.0
