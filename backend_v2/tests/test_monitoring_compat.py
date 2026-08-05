from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend_v2.api.monitoring_router import router as monitoring_router, _resolve_websocket_status
from backend_v2.core import dependencies as deps


class StubMonitoringManager:
    def __init__(self) -> None:
        self.calls = []

    def handle_event(self, event_type: str, payload: dict) -> None:
        self.calls.append((event_type, payload))


class StubMonitoringEngine:
    def summarize(self) -> dict:
        return {"total_samples": 3, "avg_mean": 0.42}

    def detect_drift(self, window: int = 2, threshold: float = 0.25) -> dict:
        return {"drift": True, "delta": 0.4}


class StubMonitoringRepository:
    def list(self, namespace: str) -> list[dict]:
        return [{"namespace": namespace, "count": 1}]

    def get_latest(self, namespace: str) -> dict | None:
        return {"namespace": namespace, "count": 1}


class StubMonitoringRuntime:
    def start(self) -> None:
        return None


class StubEventBus:
    def health_check(self) -> dict:
        return {"service": "event_bus", "status": "HEALTHY"}


def build_app():
    app = FastAPI()
    app.include_router(monitoring_router, prefix="/api/v1")
    app.dependency_overrides[deps.get_monitoring_manager] = lambda: StubMonitoringManager()
    app.dependency_overrides[deps.get_monitoring_engine] = lambda: StubMonitoringEngine()
    app.dependency_overrides[deps.get_monitoring_repository] = lambda: StubMonitoringRepository()
    app.dependency_overrides[deps.get_monitoring_runtime] = lambda: StubMonitoringRuntime()
    app.dependency_overrides[deps.get_event_bus] = lambda: StubEventBus()
    return app


def test_monitoring_health_endpoint_is_available():
    app = build_app()
    client = TestClient(app)

    response = client.get("/api/v1/monitoring/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_monitoring_health_includes_learning_status():
    app = build_app()
    client = TestClient(app)

    response = client.get("/api/v1/monitoring/health")
    assert response.status_code == 200
    assert "learning" in response.json()
    assert "status" in response.json()["learning"]


def test_monitoring_runtime_endpoint_is_available():
    app = build_app()
    client = TestClient(app)

    response = client.get("/api/v1/monitoring/runtime")
    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ok"
    assert "application" in payload
    assert "resources" in payload
    assert "services" in payload


def test_monitoring_projection_endpoint_is_available():
    app = build_app()
    client = TestClient(app)

    response = client.get("/api/v1/monitoring/projection")
    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ok"
    assert "runtime" in payload
    assert "websocket" in payload
    assert "eventBus" in payload


def test_websocket_status_normalizes_connected_states():
    class StubFeed:
        def __init__(self) -> None:
            self.health_check = lambda: {"connection": "CONNECTED", "status": "CONNECTED"}

    payload = _resolve_websocket_status(StubFeed())

    assert payload["connected"] is True
    assert payload["connection"] == "connected"
