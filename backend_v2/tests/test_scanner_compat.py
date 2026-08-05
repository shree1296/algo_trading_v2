from types import SimpleNamespace

from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend_v2.api.scanner_router import router as scanner_router
from backend_v2.core import dependencies as deps
from backend_v2.core.dependency_container import DependencyContainer
from backend_v2.core.lifecycle import LifecycleManager
from backend_v2.core.registry import ServiceRegistry


def _reset_shared_singletons() -> None:
    ServiceRegistry._shared_services.clear()
    DependencyContainer._shared_instances.clear()
from backend_v2.core.event_bus import event_bus
from backend_v2.layer5_scanners.scanner_manager import ScannerManager


class StubScannerManager:
    def __init__(self) -> None:
        self.started = False
        self.stopped = False
        self.status = {"running": True, "status": "RUNNING", "candidates": [], "history": []}
        self._history = []
        self._results = [{"symbol": "NIFTY", "score": 80.0, "reason": "momentum"}]
        self._candidates = [{"symbol": "NIFTY", "score": 80.0, "reason": "momentum"}]
        self._config = {"mode": "legacy", "enabled": True}
        self._runtime = {"active": True, "layer": "layer5"}

    def start(self) -> dict:
        self.started = True
        self.status = {**self.status, "running": True, "status": "RUNNING"}
        event_bus.publish_sync("SCANNER_STARTED", {"status": "RUNNING"})
        event_bus.publish_sync("SCANNER_STATUS_UPDATED", self.status)
        return self.status

    def stop(self) -> dict:
        self.stopped = True
        self.status = {**self.status, "running": False, "status": "STOPPED"}
        event_bus.publish_sync("SCANNER_STOPPED", {"status": "STOPPED"})
        event_bus.publish_sync("SCANNER_STATUS_UPDATED", self.status)
        return self.status

    def get_status(self) -> dict:
        return self.status

    def get_history(self) -> list[dict]:
        return self._history

    def get_results(self) -> list[dict]:
        return self._results

    def get_candidates(self) -> list[dict]:
        return self._candidates

    def get_config(self) -> dict:
        return self._config

    def get_runtime(self) -> dict:
        return self._runtime

    def pause(self) -> dict:
        self.status = {**self.status, "running": False, "status": "PAUSED"}
        event_bus.publish_sync("SCANNER_STATUS_UPDATED", self.status)
        return self.status

    def resume(self) -> dict:
        self.status = {**self.status, "running": True, "status": "RUNNING"}
        event_bus.publish_sync("SCANNER_STATUS_UPDATED", self.status)
        return self.status


def build_app():
    app = FastAPI()
    app.include_router(scanner_router, prefix="/api/v1")
    app.dependency_overrides[deps.get_scanner_manager] = lambda: StubScannerManager()
    return app


def test_scanner_compat_routes_and_mapping():
    app = build_app()
    client = TestClient(app)

    start = client.post("/api/v1/scanner/start")
    assert start.status_code == 200
    assert start.json()["running"] is True

    status = client.get("/api/v1/scanner/status")
    assert status.status_code == 200
    assert status.json()["status"] == "RUNNING"

    stop = client.post("/api/v1/scanner/stop")
    assert stop.status_code == 200
    assert stop.json()["running"] is False

    history = client.get("/api/v1/scanner/history")
    assert history.status_code == 200
    assert isinstance(history.json()["history"], list)

    results = client.get("/api/v1/scanner/results")
    assert results.status_code == 200
    assert results.json()["results"][0]["symbol"] == "NIFTY"

    candidates = client.get("/api/v1/scanner/candidates")
    assert candidates.status_code == 200
    assert candidates.json()["candidates"][0]["symbol"] == "NIFTY"

    config = client.get("/api/v1/scanner/config")
    assert config.status_code == 200
    assert config.json()["config"]["mode"] == "legacy"

    runtime = client.get("/api/v1/scanner/runtime")
    assert runtime.status_code == 200
    assert runtime.json()["runtime"]["layer"] == "layer5"


def test_scanner_status_exposes_live_decision_funnel():
    class FunnelScannerManager:
        def get_status(self) -> dict:
            return {
                "running": True,
                "status": "RUNNING",
                "scanned_count": 12,
                "prediction_count": 3,
                "decision_funnel": {
                    "scanned": 12,
                    "passed_liquidity": 8,
                    "passed_flow_filters": 5,
                    "passed_regime_filters": 2,
                    "passed_risk_filters": 1,
                    "passed_entry_threshold": 1,
                    "captured": 3,
                    "resolved": 0,
                },
            }

        def get_history(self) -> list[dict]:
            return []

        def get_results(self) -> list[dict]:
            return []

        def get_candidates(self) -> list[dict]:
            return []

        def get_config(self) -> dict:
            return {}

        def get_runtime(self) -> dict:
            return {}

    app = FastAPI()
    app.include_router(scanner_router, prefix="/api/v1")
    app.dependency_overrides[deps.get_scanner_manager] = lambda: FunnelScannerManager()
    client = TestClient(app)

    response = client.get("/api/v1/scanner/status")
    assert response.status_code == 200
    assert response.json()["decision_funnel"]["scanned"] == 12
    assert response.json()["decision_funnel"]["passed_liquidity"] == 8
    assert response.json()["decision_funnel"]["passed_risk_filters"] == 1


def test_scanner_lifecycle_registration():
    _reset_shared_singletons()
    lifecycle = LifecycleManager(
        service_registry=ServiceRegistry(),
        dependency_container=DependencyContainer(),
    )
    lifecycle._initialize_layer5()
    assert lifecycle.service_registry.has("scanner_manager")
    assert lifecycle.dependency_container.resolve("scanner_manager") is not None

    lifecycle.service_registry.register("probability_engine", object())
    lifecycle.service_registry.register("signal_engine", object())
    lifecycle.service_registry.register("execution_engine", object())
    lifecycle._wire_layer5_pipeline()

    assert lifecycle.service_registry.has("scanner_runtime")
    assert lifecycle.dependency_container.resolve("scanner_runtime") is not None


def test_wire_layer5_pipeline_replaces_existing_scanner_manager_in_dependency_container():
    _reset_shared_singletons()
    lifecycle = LifecycleManager(
        service_registry=ServiceRegistry(),
        dependency_container=DependencyContainer(),
    )

    class StubRegistry:
        def initialize(self) -> None:
            return None

    lifecycle.service_registry.register("scanner_registry", StubRegistry())
    lifecycle.service_registry.register("candidate_ranker", object())
    lifecycle.service_registry.register("scanner_enhancer", object())
    lifecycle.service_registry.register("probability_engine", SimpleNamespace())
    lifecycle.service_registry.register("signal_engine", SimpleNamespace())
    lifecycle.service_registry.register("execution_engine", SimpleNamespace())

    existing_manager = object()
    lifecycle.dependency_container.register("scanner_manager", existing_manager)

    lifecycle._wire_layer5_pipeline()

    resolved_manager = lifecycle.dependency_container.resolve("scanner_manager")
    assert resolved_manager is not existing_manager
    assert resolved_manager is lifecycle.service_registry.get("scanner_manager")


def test_wire_layer5_pipeline_reuses_existing_real_scanner_manager():
    _reset_shared_singletons()
    lifecycle = LifecycleManager(
        service_registry=ServiceRegistry(),
        dependency_container=DependencyContainer(),
    )

    lifecycle.service_registry.register("scanner_registry", object())
    lifecycle.service_registry.register("candidate_ranker", object())
    lifecycle.service_registry.register("scanner_enhancer", object())
    lifecycle.service_registry.register("probability_engine", SimpleNamespace())
    lifecycle.service_registry.register("signal_engine", SimpleNamespace())
    lifecycle.service_registry.register("execution_engine", SimpleNamespace())

    existing_manager = ScannerManager()
    lifecycle.service_registry.register("scanner_manager", existing_manager)
    lifecycle.dependency_container.register("scanner_manager", existing_manager)

    lifecycle._wire_layer5_pipeline()

    assert lifecycle.dependency_container.resolve("scanner_manager") is existing_manager
    assert lifecycle.service_registry.get("scanner_manager") is existing_manager
    assert lifecycle.service_registry.get("scanner_runtime") is not None
