from __future__ import annotations

import asyncio
import sys
import os
from pathlib import Path
from types import SimpleNamespace

from fastapi.testclient import TestClient

# Ensure the project root is on sys.path for direct python execution
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))

from backend_v2.core.application import create_app
from backend_v2.core.event_bus import EventBus
from backend_v2.core.lifecycle import LifecycleManager
from backend_v2.layer2_runtime.runtime_manager import RuntimeManager
from backend_v2.layer2_runtime.scheduler import Scheduler
from backend_v2.layer2_runtime.scheduler_runtime import SchedulerRuntime
from backend_v2.storage.portfolio_repository import PortfolioRepository

REPORT_PATH = Path(__file__).resolve().parents[1] / "PRODUCTION_READINESS_REPORT.md"


def test_production_readiness_report_exists() -> None:
    assert REPORT_PATH.exists(), "Production readiness report should be generated for validation"


def test_application_bootstrap_exposes_health_and_compatibility_routes() -> None:
    app = create_app()
    with TestClient(app) as client:
        health = client.get("/health")
        assert health.status_code == 200
        payload = health.json()
        assert "status" in payload or "components" in payload

        dashboard = client.get("/api/v1/market/dashboard")
        assert dashboard.status_code == 200
        body = dashboard.json()
        assert body["nifty"]["symbol"] == "NIFTY"
        assert body["banknifty"]["symbol"] == "BANKNIFTY"

        with client.websocket_connect("/api/v1/ws/market") as websocket:
            first = websocket.receive_json()
            assert first["event_type"] == "connection_established"


def test_event_bus_subscribers_dispatch_and_health_check() -> None:
    bus = EventBus()
    received: list[dict[str, bool]] = []

    def handler(payload: dict[str, bool]) -> None:
        received.append(payload)

    bus.subscribe("demo", handler)
    bus.publish_sync("demo", {"ok": True})

    assert received == [{"ok": True}]
    health = bus.health_check()
    assert health["service"] == "event_bus"
    assert health["subscriber_count"] >= 1


def test_scheduler_and_runtime_support_dependency_ordering_and_retry() -> None:
    class RecordingMonitor:
        def __init__(self) -> None:
            self.errors: list[str] = []

        def record_error(self, _service: str, exc: Exception) -> None:
            self.errors.append(str(exc))

    monitor = RecordingMonitor()
    scheduler = Scheduler(monitor=monitor)
    events: list[str] = []

    async def first_job() -> None:
        events.append("first")

    attempts = {"count": 0}

    async def flaky_job() -> None:
        attempts["count"] += 1
        if attempts["count"] < 2:
            raise RuntimeError("boom")
        events.append("second")

    scheduler.register_job("first", first_job)
    scheduler.register_job("second", flaky_job, depends_on=["first"], retry=1)

    asyncio.run(scheduler.run_job("second"))

    assert events == ["first", "second"]
    assert attempts["count"] == 2
    assert monitor.errors == []


def test_runtime_manager_transitions_through_ready_running_paused_and_stopped() -> None:
    container = SimpleNamespace(resolve=lambda name: {
        "runtime_state": SimpleNamespace(boot_time=None, runtime_mode=None, overall_health=None, touch=lambda: None),
        "scheduler": SimpleNamespace(resume=lambda: None, pause=lambda: None, cancel_all=lambda: None),
        "heartbeat": SimpleNamespace(start=lambda: None, stop=lambda: None),
        "service_monitor": SimpleNamespace(update_status=lambda *args, **kwargs: None, record_restart=lambda *args, **kwargs: None),
    }.get(name))

    manager = RuntimeManager(container)
    manager.initialize()
    assert manager.status_value == "READY"

    manager.start()
    assert manager.status_value == "RUNNING"

    manager.pause()
    assert manager.status_value == "PAUSED"

    manager.resume()
    assert manager.status_value == "RUNNING"

    manager.stop()
    assert manager.status_value == "STOPPED"


def test_scheduler_runtime_publishes_snapshot_and_close_events() -> None:
    class FakeRepository:
        def __init__(self) -> None:
            self.saved: list[tuple[str, dict[str, object]]] = []

        def save(self, namespace: str, payload: dict[str, object]) -> dict[str, object]:
            self.saved.append((namespace, payload))
            return payload

    class FakeContainer:
        def __init__(self) -> None:
            self.repositories = {
                "portfolio_repository": FakeRepository(),
                "capital_repository": FakeRepository(),
                "analytics_repository": FakeRepository(),
                "monitoring_repository": FakeRepository(),
                "learning_repository": FakeRepository(),
                "research_repository": FakeRepository(),
                "market_memory_repository": FakeRepository(),
                "outcome_repository": FakeRepository(),
            }

        def resolve(self, name: str):
            return self.repositories.get(name)

    published: list[tuple[str, dict[str, object]]] = []

    class FakeBus:
        def publish_threadsafe(self, event_type: str, payload: dict[str, object] | None = None) -> None:
            published.append((event_type, payload or {}))

    container = FakeContainer()
    runtime = SchedulerRuntime(container=container, scheduler=Scheduler(), event_bus=FakeBus())

    asyncio.run(runtime.run_market_snapshot())
    asyncio.run(runtime.run_market_close())

    assert any(name == "MARKET_SNAPSHOT_EVENT" for name, _ in published)
    assert any(name == "MARKET_CLOSE_EVENT" for name, _ in published)
    assert container.repositories["portfolio_repository"].saved


def test_repositories_store_and_retrieve_latest_snapshots() -> None:
    repo = PortfolioRepository()
    repo.save("snapshots", {"value": 1})
    repo.save("snapshots", {"value": 2})

    assert repo.list("snapshots") == [{"value": 1}, {"value": 2}]
    assert repo.get_latest("snapshots") == {"value": 2}
    assert repo.list("missing") == []
    assert repo.get_latest("missing") is None


def test_lifecycle_manager_bootstrap_reports_layer_statuses() -> None:
    health_manager = SimpleNamespace(update_component=lambda *args, **kwargs: None, health_check=lambda: {"status": "READY"})
    lifecycle = LifecycleManager(health_manager=health_manager)
    result = lifecycle.bootstrap()

    assert "layer0" in result
    assert result["layer0"]["status"] == "READY"
    assert result["layer23"]["status"] in {"READY", "NOT_STARTED"}
