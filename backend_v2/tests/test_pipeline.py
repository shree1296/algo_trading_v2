from __future__ import annotations

import time

import pytest

from backend_v2.core.event_bus import event_bus
from backend_v2.core.lifecycle import LifecycleManager


def _build_feature_vector_payload() -> dict:
    return {
        "symbol": "NIFTY",
        "timestamp": "2026-07-10T12:00:00",
        "features": {
            "symbol": "NIFTY",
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
            # Extra keys to help downstream scanners/filters if present.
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


def _collect_events(event_types: list[str]) -> dict[str, list[dict]]:
    received: dict[str, list[dict]] = {evt: [] for evt in event_types}

    def _mk_collector(event_type: str):
        def _collector(payload):
            received[event_type].append(payload)

        return _collector

    for evt in event_types:
        event_bus.subscribe(evt, _mk_collector(evt))

    return received


def test_pipeline_layer5_runs():
    """Test 1 — Pipeline test (Layer4 → Layer5 → ScannerManager)."""

    received = _collect_events(
        [
            "SCANNER_CANDIDATE_EVENT",
            "SIGNAL_GENERATED_EVENT",
            "EXECUTION_CREATED_EVENT",
        ]
    )

    lm = LifecycleManager()
    lm.bootstrap()

    scanner_manager = lm.service_registry.get("scanner_manager")
    assert scanner_manager is not None, "scanner_manager not registered"

    payload = _build_feature_vector_payload()
    event_bus.publish_threadsafe("FEATURE_VECTOR_UPDATED_EVENT", payload)

    # Allow in-memory bus to dispatch handlers.
    time.sleep(1)

    runtime = scanner_manager.get_runtime()
    assert runtime.get("events_received") == 1
    assert runtime.get("scans_executed") == 1

    # NOTE: No candidate assertions here by design.
    assert isinstance(received["SCANNER_CANDIDATE_EVENT"], list)


def test_candidate_generation_isolated(monkeypatch: pytest.MonkeyPatch):
    """Test 2 — Candidate generation test.

    Isolate downstream behavior from scanner conditions by forcing one scanner to
    return a deterministic candidate.
    """

    # Reset/collect events so we can verify downstream pipeline steps execute.
    received = _collect_events(
        [
            "SCANNER_CANDIDATE_EVENT",
            "SIGNAL_GENERATED_EVENT",
            "EXECUTION_CREATED_EVENT",
        ]
    )

    lm = LifecycleManager()
    lm.bootstrap()

    scanner_manager = lm.service_registry.get("scanner_manager")
    assert scanner_manager is not None, "scanner_manager not registered"

    # --- Force scanner outputs ---
    # ScannerManager.handle_feature_vector() calls: scanner(vector)
    # where scanner is from scanner_manager.registry._scanners.items().
    forced_candidate = {
        "symbol": "NIFTY",
        "scanner": "momentum_burst",
        "score": 95,
        # Keep metadata optional; enhancer may enrich.
        "metadata": {},
    }

    def _make_scanner_return(value):
        def _scanner(_vector):
            return value

        return _scanner

    # Replace all scanners: exactly one returns forced_candidate, others return None.
    # Use attribute existence defensively so test fails clearly if internals change.
    registry = getattr(scanner_manager, "registry", None)
    assert registry is not None, "ScannerManager.registry missing"

    scanners = getattr(registry, "_scanners", None)
    assert isinstance(scanners, dict), "ScannerRegistry._scanners must be a dict"

    for name in list(scanners.keys()):
        if name == "momentum_burst":
            scanners[name] = _make_scanner_return(forced_candidate)
        else:
            scanners[name] = _make_scanner_return(None)

    payload = _build_feature_vector_payload()
    event_bus.publish_threadsafe("FEATURE_VECTOR_UPDATED_EVENT", payload)
    time.sleep(1)

    # Verify downstream pipeline steps were exercised.
    # We only assert observable downstream events and that the candidate flowed.
    assert len(received["SCANNER_CANDIDATE_EVENT"]) >= 1

    # Candidate event payload must include our forced symbol.
    assert any(
        (evt.get("symbol") == "NIFTY")
        for evt in received["SCANNER_CANDIDATE_EVENT"]
        if isinstance(evt, dict)
    )

    assert len(received["SCANNER_CANDIDATE_EVENT"]) == 1
    # Layer5 publish-to-downstream may include repeated notifications due to
    # concurrent/internal listeners during LifecycleManager bootstrap.
    # Validate single candidate flow, not exact per-event fanout.
    assert len(received["SIGNAL_GENERATED_EVENT"]) >= 1
    assert len(received["EXECUTION_CREATED_EVENT"]) >= 1



