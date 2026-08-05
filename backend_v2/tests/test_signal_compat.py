from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend_v2.api.signal_router import router as signal_router
from backend_v2.core import dependencies as deps
from backend_v2.core.dependency_container import DependencyContainer
from backend_v2.core.lifecycle import LifecycleManager
from backend_v2.core.registry import ServiceRegistry
from backend_v2.core.event_bus import event_bus
from backend_v2.core.contracts import Signal


class StubSignalManager:
    def __init__(self) -> None:
        self._signal = Signal(symbol="NIFTY", action="BUY", strength=0.8)

    def get_latest(self, symbol: str) -> Signal | None:
        return self._signal if symbol == "NIFTY" else None


class StubRepository:
    def __init__(self) -> None:
        self._storage = {
            "SIGNAL_HISTORY": [{"symbol": "NIFTY", "action": "BUY", "strength": 0.8}],
        }

    def list(self, namespace: str):
        return self._storage.get(namespace, [])


def build_app():
    app = FastAPI()
    app.include_router(signal_router, prefix="/api/v1")
    app.dependency_overrides[deps.get_signal_manager] = lambda: StubSignalManager()
    app.dependency_overrides[deps.get_market_memory_repository] = lambda: StubRepository()
    return app


def test_signal_compat_endpoints():
    app = build_app()
    client = TestClient(app)

    live = client.get("/api/v1/signals/live")
    assert live.status_code == 200
    assert live.json()["signals"][0]["symbol"] == "NIFTY"

    latest = client.get("/api/v1/signals/latest")
    assert latest.status_code == 200
    assert latest.json()["signal"]["action"] == "BUY"

    by_symbol = client.get("/api/v1/signals/NIFTY")
    assert by_symbol.status_code == 200
    assert by_symbol.json()["signal"]["symbol"] == "NIFTY"

    history = client.get("/api/v1/signals/history")
    assert history.status_code == 200
    assert history.json()["total"] == 1

    archive = client.get("/api/v1/signals/archive")
    assert archive.status_code == 200
    assert archive.json()["archive"][0]["symbol"] == "NIFTY"

    performance = client.get("/api/v1/signals/performance")
    assert performance.status_code == 200
    assert performance.json()["performance"]["total"] == 1

    explain = client.get("/api/v1/signals/explain")
    assert explain.status_code == 200
    assert explain.json()["symbol"] == "NIFTY"


def test_signal_lifecycle_integration():
    lifecycle = LifecycleManager(
        service_registry=ServiceRegistry(),
        dependency_container=DependencyContainer(),
    )
    lifecycle._initialize_layer7()
    assert lifecycle.service_registry.has("signal_manager")
    assert lifecycle.service_registry.has("signal_engine")
    assert lifecycle.dependency_container.resolve("signal_manager") is not None
