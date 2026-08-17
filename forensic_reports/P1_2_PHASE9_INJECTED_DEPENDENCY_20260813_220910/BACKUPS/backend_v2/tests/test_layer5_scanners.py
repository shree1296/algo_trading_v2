import pytest

from backend_v2.core.dependency_container import DependencyContainer
from backend_v2.core.dependencies import set_dependency_container
from backend_v2.core.event_bus import EventBus
from backend_v2.core.lifecycle import LifecycleManager
from backend_v2.core.registry import ServiceRegistry
from backend_v2.layer0.health_manager import HealthManager
from backend_v2.layer5_scanners.candidate_ranker import CandidateRanker
from backend_v2.layer5_scanners.scanner_manager import ScannerManager
from backend_v2.layer5_scanners.scanner_registry import ScannerRegistry


@pytest.fixture()
def feature_vector_payload():
    features = {
        "feature_strength": 0.85,
        "completeness_score": 100.0,
        "symbol": "NIFTYCE22000",
        "underlying": "NIFTY",
        "spot": 22000.0,
        "max_pain": 21950.0,
        "pcr": 1.45,
        "spread_pct": 0.8,
        "flow_bias": "BULLISH",
        "price_acceleration": 150.0,
        "volume_acceleration": 3.2,
        "oi_acceleration": 0.18,
        "gamma_proxy": 650000.0,
        "max_pain_distance": 150.0,
        "volatility_regime": "HIGH",
        "regime": "MOMENTUM_BULL",
        "timestamp": "2026-07-01T10:00:00",
    }
    return {
        "feature_metadata": {
            "feature_state": "READY",
        },
        "event_type": "FEATURE_VECTOR_UPDATED_EVENT",
        "symbol": "NIFTYCE22000",
        "underlying": "NIFTY",
        "timestamp": "2026-07-01T10:00:00",
        "features": features,
    }


def test_scanner_manager_emits_candidates(feature_vector_payload):
    bus = EventBus()
    registry = ScannerRegistry()
    manager = ScannerManager(bus=bus, registry=registry)
    manager.initialize()

    published = []
    bus.subscribe("SCANNER_CANDIDATE_EVENT", lambda payload: published.append(payload))

    bus.publish_sync("FEATURE_VECTOR_UPDATED_EVENT", feature_vector_payload)

    assert published
    candidate = published[0]
    assert candidate["symbol"] == "NIFTYCE22000"
    assert candidate["score"] >= 0
    assert candidate["metadata"]["scanner_name"]


def test_candidate_ranker_filters_and_sorts():
    ranker = CandidateRanker(min_score=50.0, max_candidates=2)
    candidates = [
        {"symbol": "A", "score": 30.0, "metadata": {"scanner_name": "low"}},
        {"symbol": "B", "score": 80.0, "metadata": {"scanner_name": "high"}},
        {"symbol": "C", "score": 70.0, "metadata": {"scanner_name": "mid"}},
    ]

    ranked = ranker.rank(candidates)
    assert [item["symbol"] for item in ranked] == ["B", "C"]


def test_candidate_ranker_default_max_candidates_is_100():
    ranker = CandidateRanker(min_score=0.0)
    assert ranker.max_candidates == 100

    candidates = [
        {"symbol": f"SYM{i}", "score": float(i), "metadata": {"scanner_name": "scanner"}}
        for i in range(120)
    ]

    ranked = ranker.rank(candidates)
    assert len(ranked) == 100
    assert ranked[0]["symbol"] == "SYM119"


def test_scanner_registry_emits_fair_value_gap_candidate_when_thresholds_met():
    registry = ScannerRegistry()
    registry.initialize()
    scanner = registry.get("fair_value_gap")

    assert scanner is not None

    payload = {
        "symbol": "BANKNIFTY",
        "fvg_gap_pct": 1.2,
        "fvg_direction": "bullish",
        "fvg_timeframe": "15m",
        "price_acceleration": 90.0,
        "volume_acceleration": 2.8,
        "oi_acceleration": 0.12,
        "feature_strength": 0.85,
        "regime": "TREND",
        "scanner_config": {
            "fvg_min_gap_pct": 0.8,
            "fvg_min_volume_accel": 1.5,
            "fvg_min_oi_accel": 0.05,
            "fvg_min_feature_strength": 0.5,
            "fvg_min_score": 70.0,
        },
    }

    candidate = scanner(payload)

    assert candidate["score"] >= 70.0
    assert candidate["metadata"]["scanner_name"] == "fair_value_gap"
    assert candidate["metadata"]["timeframe"] == "15m"


def test_scanner_manager_runtime_lifecycle_updates_counters(feature_vector_payload):
    bus = EventBus()
    registry = ScannerRegistry()
    manager = ScannerManager(bus=bus, registry=registry)

    assert manager.start() is True
    assert manager.get_status()["running"] is True
    assert manager.get_status()["status"] == "RUNNING"

    published = []
    bus.subscribe("SCANNER_CANDIDATE_EVENT", lambda payload: published.append(payload))

    bus.publish_sync("FEATURE_VECTOR_UPDATED_EVENT", feature_vector_payload)

    status = manager.get_status()
    assert published
    assert status["runtime"]["events_received"] >= 1
    assert status["runtime"]["scans_executed"] >= 1
    assert status["runtime"]["candidates_generated"] >= 1
    assert status["runtime"]["candidates_published"] >= 1

    assert manager.stop() is True
    assert manager.get_status()["running"] is False
    assert manager.get_status()["status"] == "STOPPED"


def test_scanner_manager_replaces_duplicate_candidates_by_symbol():
    manager = ScannerManager(bus=EventBus(), registry=ScannerRegistry())

    manager._publish_candidate_event(
        {"symbol": "NIFTYCE22000", "score": 10.0, "metadata": {"scanner_name": "first"}},
        {"symbol": "NIFTYCE22000"},
        "trace-1",
        "candidate-1",
        {},
        {},
        [],
        0.0,
    )
    manager._publish_candidate_event(
        {"symbol": "NIFTYCE22000", "score": 95.0, "metadata": {"scanner_name": "second"}},
        {"symbol": "NIFTYCE22000"},
        "trace-2",
        "candidate-2",
        {},
        {},
        [],
        0.0,
    )

    candidates = manager.get_candidates()
    assert len(candidates) == 1
    assert candidates[0]["candidate_id"] == "candidate-2"
    assert candidates[0]["score"] == 95.0


def test_runtime_initialization_registers_layer5_services():
    lifecycle = LifecycleManager(
        health_manager=HealthManager(),
        service_registry=ServiceRegistry(),
        dependency_container=DependencyContainer(),
    )
    result = lifecycle.bootstrap()

    assert result["layer5"]["status"] == "READY"
    assert lifecycle.service_registry.has("scanner_registry")
    assert lifecycle.service_registry.has("scanner_runtime")
    assert lifecycle.service_registry.has("scanner_manager")


def test_dependency_container_providers():
    container = DependencyContainer()
    container.register("scanner_manager", ScannerManager())
    container.register("scanner_runtime", object())
    set_dependency_container(container)

    from backend_v2.core.dependencies import get_scanner_manager

    assert get_scanner_manager() is container.resolve("scanner_manager")
