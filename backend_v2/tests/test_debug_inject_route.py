import os
from types import SimpleNamespace

from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend_v2.api.routes.debug_inject import router as debug_inject_router
from backend_v2.core.event_bus import EventBus, event_bus
from backend_v2.layer5_scanners.candidate_ranker import CandidateRanker
from backend_v2.layer5_scanners.scanner_enhancer import ScannerEnhancer
from backend_v2.layer5_scanners.scanner_manager import ScannerManager


def test_debug_inject_route_is_enabled_when_environment_is_dev(monkeypatch) -> None:
    monkeypatch.delenv("ENABLE_DEBUG_ENDPOINTS", raising=False)
    monkeypatch.setenv("ENVIRONMENT", "PROD")

    # Simulate the env changing after the module has already been imported.
    monkeypatch.setenv("ENVIRONMENT", "DEV")

    received: list[dict] = []

    def capture(payload: dict) -> None:
        received.append(payload)

    event_bus.subscribe("FEATURE_VECTOR_UPDATED_EVENT", capture)

    app = FastAPI()
    app.include_router(debug_inject_router)
    client = TestClient(app)

    response = client.post("/debug/inject_candidate", json={"symbol": "NIFTY_TEST"})

    assert response.status_code == 200
    assert response.json()["symbol"] == "NIFTY_TEST"
    assert received
    assert received[-1]["symbol"] == "NIFTY_TEST"


def test_debug_inject_route_generates_scanner_candidate(monkeypatch) -> None:
    monkeypatch.setenv("ENVIRONMENT", "DEV")
    monkeypatch.setenv("ENABLE_DEBUG_ENDPOINTS", "true")

    bus = EventBus()
    manager = ScannerManager(
        bus=bus,
        ranker=CandidateRanker(min_score=50.0, max_candidates=5),
        enhancer=ScannerEnhancer(),
        probability_engine=SimpleNamespace(score_candidate=lambda payload: {"probability": 0.92}),
        signal_generator=SimpleNamespace(generate_signal=lambda probability_result: {"symbol": probability_result.get("symbol", "TEST"), "side": "BUY"}),
        execution_engine=SimpleNamespace(execute=lambda signal: {"status": "FILLED", "symbol": signal.get("symbol"), "order_id": "DBG-1"}),
    )
    manager.initialize()

    published: list[dict] = []
    bus.subscribe("SCANNER_CANDIDATE_EVENT", published.append)

    app = FastAPI()
    app.include_router(debug_inject_router)
    client = TestClient(app)

    # Force the debug route to use the same event bus as the manager under test.
    import backend_v2.api.routes.debug_inject as debug_inject_module

    monkeypatch.setattr(debug_inject_module, "get_event_bus", lambda: bus)

    response = client.post("/debug/inject_candidate", json={"symbol": "DEBUG_TARGET"})

    assert response.status_code == 200
    assert published, "expected scanner candidate event to be emitted"
    assert published[-1]["symbol"] == "DEBUG_TARGET"
    assert manager.get_candidates(), "expected scanner manager to store a candidate"
