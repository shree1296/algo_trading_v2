from __future__ import annotations

import time
from typing import Any

from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend_v2.api.routes.runtime_debug import router as runtime_debug_router
from backend_v2.api.scanner_router import router as scanner_router
from backend_v2.core.dependencies import set_dependency_container
from backend_v2.core.event_bus import event_bus
from backend_v2.core.lifecycle import LifecycleManager


def _build_feature_vector_payload(symbol: str) -> dict[str, Any]:
    return {
        "symbol": symbol,
        "timestamp": "2026-07-10T12:00:00",
        "features": {
            "symbol": symbol,
            "price_acceleration": 1.2,
            "volume_acceleration": 1.1,
            "oi_acceleration": 1.3,
            "pcr": 0.92,
            "gamma_proxy": 1.1,
            "market_regime": "TRENDING",
        },
        "normalized_features": {
            "PRICE_ACCELERATION": 1.2,
            "VOLUME_ACCELERATION": 1.1,
            "OI_ACCELERATION": 1.3,
            "PCR": 0.92,
            "GAMMA_PROXY": 1.1,
            "MAX_PAIN_DISTANCE": 1.0,
            "SPREAD_PCT": 0.5,
            "LIQUIDITY_SCORE": 1.0,
            "CONFIDENCE": 1.0,
        },
        "market_data": {
            "volume": 120000,
            "oi": 250000,
            "iv": 15,
        },
    }


def _force_single_candidate(scanner_manager: Any, forced_candidate: dict[str, Any]) -> None:
    registry = getattr(scanner_manager, "registry", None)
    assert registry is not None, "ScannerManager.registry missing"
    scanners = getattr(registry, "_scanners", None)
    assert isinstance(scanners, dict), "ScannerRegistry._scanners must be a dict"

    def _make_scanner_return(value: dict[str, Any] | None):
        def _scanner(_vector: dict[str, Any]) -> dict[str, Any] | None:
            return value

        return _scanner

    for name in list(scanners.keys()):
        scanners[name] = _make_scanner_return(forced_candidate if name == "momentum_burst" else None)


def _find_execution_result(candidates: list[dict[str, Any]], symbol: str) -> dict[str, Any]:
    matches = [
        candidate.get("execution_result")
        for candidate in candidates
        if candidate.get("symbol") == symbol and isinstance(candidate.get("execution_result"), dict)
    ]
    assert matches, f"No execution_result found for symbol={symbol}. Candidates={candidates}"
    return matches[-1]


def _assert_required_execution_metadata(execution_result: dict[str, Any]) -> None:
    assert execution_result is not None
    assert "order_id" in execution_result
    assert "broker" in execution_result
    assert "status" in execution_result
    assert "slippage" in execution_result


def test_execution_metadata_survives_runtime_and_rest_api() -> None:
    symbol = "NIFTY_P5_METADATA"

    lm = LifecycleManager()
    lm.bootstrap()
    set_dependency_container(lm.dependency_container)

    execution_engine = lm.service_registry.get("execution_engine")
    assert execution_engine is not None, "execution_engine not registered"

    direct_execution = execution_engine.execute({"symbol": symbol, "action": "BUY", "quantity": 1})
    assert direct_execution.order_id is not None
    assert direct_execution.broker is not None
    assert direct_execution.status is not None
    assert direct_execution.slippage is not None

    scanner_manager = lm.service_registry.get("scanner_manager")
    assert scanner_manager is not None, "scanner_manager not registered"

    forced_candidate = {
        "symbol": symbol,
        "scanner": "momentum_burst",
        "score": 95,
        "metadata": {},
    }
    _force_single_candidate(scanner_manager, forced_candidate)

    event_bus.publish_threadsafe("FEATURE_VECTOR_UPDATED_EVENT", _build_feature_vector_payload(symbol))
    time.sleep(1)

    stored_execution = _find_execution_result(scanner_manager.get_candidates(), symbol)
    _assert_required_execution_metadata(stored_execution)

    app = FastAPI()
    app.include_router(runtime_debug_router)
    app.include_router(scanner_router, prefix="/api/v1")
    client = TestClient(app)

    runtime_response = client.get("/debug/runtime")
    assert runtime_response.status_code == 200
    runtime_candidates = runtime_response.json()["SECTION_14"]["scanner_candidates"]
    runtime_execution = _find_execution_result(runtime_candidates, symbol)

    api_response = client.get("/api/v1/scanner/candidates")
    assert api_response.status_code == 200
    api_execution = _find_execution_result(api_response.json()["candidates"], symbol)

    _assert_required_execution_metadata(runtime_execution)
    _assert_required_execution_metadata(api_execution)

    assert stored_execution["order_id"] == runtime_execution["order_id"]
    assert stored_execution["broker"] == runtime_execution["broker"]
    assert stored_execution["status"] == runtime_execution["status"]
    assert stored_execution["slippage"] == runtime_execution["slippage"]

    assert stored_execution["order_id"] == api_execution["order_id"]
    assert stored_execution["broker"] == api_execution["broker"]
    assert stored_execution["status"] == api_execution["status"]
    assert stored_execution["slippage"] == api_execution["slippage"]
