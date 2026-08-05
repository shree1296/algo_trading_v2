import threading
import time
from concurrent.futures import ThreadPoolExecutor

from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend_v2.core.event_bus import EventBus
from backend_v2.services.learning_service import LearningService, learning_service
from backend_v2.api import debug_router


def test_replay_after_restart_reinitializes_and_serves_apis():
    bus = EventBus()
    service = LearningService(bus=bus)
    # Start, publish event, stop, then verify APIs return unavailable
    service.start()
    bus.publish_sync("ANALYTICS_UPDATED_EVENT", {"accuracy": {"accuracy": 0.9, "accuracy_percent": 90.0}})
    assert service.get_summary()["overallAccuracy"] == 90.0

    # Simulate graceful shutdown
    service.stop()
    # After stop, summary should report unavailable
    summary = service.get_summary()
    assert "status" in summary and summary["status"] == "unavailable"

    # Restart the service; APIs should be functional but empty until new events arrive
    service.start()
    summary_after = service.get_summary()
    assert "status" in summary_after and summary_after["status"] == "unavailable"

    # Now publish new event and ensure projection rebuilds
    bus.publish_sync("ANALYTICS_UPDATED_EVENT", {"accuracy": {"accuracy": 0.85, "accuracy_percent": 85.0}})
    refreshed = service.get_summary()
    assert refreshed["overallAccuracy"] == 85.0


def test_duplicate_and_out_of_order_events_do_not_corrupt_projection():
    bus = EventBus()
    service = LearningService(bus=bus)
    service.start()

    # Publish out-of-order: lower accuracy first, then higher, then duplicate
    bus.publish_sync("ANALYTICS_UPDATED_EVENT", {"accuracy": {"accuracy": 0.6, "accuracy_percent": 60.0}})
    bus.publish_sync("ANALYTICS_UPDATED_EVENT", {"accuracy": {"accuracy": 0.8, "accuracy_percent": 80.0}})
    bus.publish_sync("ANALYTICS_UPDATED_EVENT", {"accuracy": {"accuracy": 0.8, "accuracy_percent": 80.0}})

    assert service.get_summary()["overallAccuracy"] == 80.0


def test_rapid_event_bursts_and_concurrent_rest_requests():
    bus = EventBus()
    service = LearningService(bus=bus)
    service.start()

    app = FastAPI()
    app.include_router(debug_router.router)
    client = TestClient(app)

    def _request_runtime():
        r = client.get("/debug/learning-runtime")
        assert r.status_code == 200

    # Burst publish while concurrent REST requests are served
    with ThreadPoolExecutor(max_workers=20) as executor:
        # Kick off concurrent REST requests
        futures = [executor.submit(_request_runtime) for _ in range(20)]
        # Rapid burst of events
        for i in range(200):
            val = 0.5 + (i % 50) / 100.0
            bus.publish_sync("ANALYTICS_UPDATED_EVENT", {"accuracy": {"accuracy": val, "accuracy_percent": val * 100.0}})
        for f in futures:
            f.result()

    runtime = service.get_runtime()
    assert runtime["events_seen"] >= 200
    assert runtime["subscription_health"] == "healthy"


def test_service_handles_graceful_shutdown_under_load():
    bus = EventBus()
    service = LearningService(bus=bus)
    service.start()

    # Start a background thread publishing events
    stop_flag = threading.Event()

    def publisher():
        while not stop_flag.is_set():
            bus.publish_sync("ANALYTICS_UPDATED_EVENT", {"accuracy": {"accuracy": 0.7}})
            time.sleep(0.001)

    t = threading.Thread(target=publisher)
    t.start()

    # Allow some traffic, then stop service
    time.sleep(0.05)
    service.stop()
    stop_flag.set()
    t.join(timeout=1.0)

    # After stop ensure no exceptions and service is in stopped state
    rt = service.get_runtime()
    assert rt["initialized"] is False
    assert rt["subscription_health"] == "stopped"
