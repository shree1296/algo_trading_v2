import threading

import pytest

from backend_v2.core.dependency_container import DependencyContainer
from backend_v2.core.dependencies import set_dependency_container
from backend_v2.core.event_bus import EventBus
from backend_v2.core.lifecycle import LifecycleManager
from backend_v2.core.registry import ServiceRegistry
from backend_v2.layer0.health_manager import HealthManager
from backend_v2.layer12_patterns.feature_importance import FeatureImportance
from backend_v2.layer12_patterns.market_behavior import MarketBehavior
from backend_v2.layer12_patterns.pattern_discovery import PatternDiscovery
from backend_v2.layer12_patterns.pattern_manager import PatternManager
from backend_v2.layer12_patterns.pattern_registry import PatternRegistry
from backend_v2.layer12_patterns.pattern_runtime import PatternRuntime
from backend_v2.storage.pattern_repository import PatternRepository


def test_pattern_discovery_discovers_repeating_structures():
    discovery = PatternDiscovery()
    records = [
        {"scanner": "MOMENTUM", "regime": "TREND", "outcome": "UP", "predicted_probability": 0.8, "pnl": 12.5, "holding_time": 3},
        {"scanner": "MOMENTUM", "regime": "TREND", "outcome": "UP", "predicted_probability": 0.75, "pnl": 9.0, "holding_time": 4},
        {"scanner": "BREAKOUT", "regime": "RANGE", "outcome": "DOWN", "predicted_probability": 0.2, "pnl": -5.0, "holding_time": 2},
    ]

    patterns = discovery.discover(records)
    assert patterns
    assert any(item["scanner"] == "MOMENTUM" for item in patterns)


def test_feature_importance_ranks_features():
    engine = FeatureImportance()
    features = [
        {"feature": "volatility", "value": 0.9, "outcome": "UP"},
        {"feature": "momentum", "value": 0.8, "outcome": "UP"},
        {"feature": "oi", "value": 0.2, "outcome": "DOWN"},
    ]

    importance = engine.evaluate(features)
    assert importance["top_features"]
    assert importance["weak_features"]


def test_market_behavior_measurement_is_available():
    behavior = MarketBehavior()
    records = [
        {"regime": "TREND", "pnl": 4.0, "holding_time": 3},
        {"regime": "TREND", "pnl": 6.0, "holding_time": 4},
        {"regime": "RANGE", "pnl": -2.0, "holding_time": 2},
    ]

    result = behavior.evaluate(records)
    assert result["trend_behavior"] >= 0
    assert result["range_behavior"] >= 0


def test_pattern_manager_subscribes_and_publishes_event():
    bus = EventBus()
    repo = PatternRepository()
    manager = PatternManager(bus=bus, repository=repo)
    manager.initialize()

    published = []
    bus.subscribe("PATTERN_DISCOVERED_EVENT", lambda payload: published.append(payload))

    bus.publish_sync(
        "OUTCOME_RECORDED_EVENT",
        {
            "prediction_id": "p1",
            "predicted_probability": 0.8,
            "expected_direction": "UP",
            "outcome": "UP",
            "scanner": "MOMENTUM",
            "regime": "TREND",
            "pnl": 12.5,
            "holding_time": 3,
        },
    )
    bus.publish_sync(
        "ANALYTICS_UPDATED_EVENT",
        {"metrics": {"accuracy": 0.7}, "scanner_metrics": {"MOMENTUM": 0.8}},
    )

    assert published
    assert repo.list("DISCOVERED_PATTERNS")


def test_pattern_manager_cache_and_thread_safety():
    manager = PatternManager()
    manager.initialize()
    payloads = [
        {"prediction_id": f"p{i}", "scanner": "MOMENTUM", "regime": "TREND", "outcome": "UP", "predicted_probability": 0.8, "pnl": 4.0, "holding_time": 2}
        for i in range(10)
    ]

    def worker(payload):
        manager.handle_outcome(payload)

    threads = [threading.Thread(target=worker, args=(payloads[i],)) for i in range(len(payloads))]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    assert len(manager.get_cache()) == 10


def test_runtime_initialization_registers_layer12_services():
    lifecycle = LifecycleManager(
        health_manager=HealthManager(),
        service_registry=ServiceRegistry(),
        dependency_container=DependencyContainer(),
    )
    result = lifecycle.bootstrap()

    assert result["layer12"]["status"] == "READY"
    assert lifecycle.service_registry.has("pattern_manager")
    assert lifecycle.service_registry.has("pattern_discovery")
    assert lifecycle.service_registry.has("feature_importance")
    assert lifecycle.service_registry.has("market_behavior")


def test_dependency_container_providers():
    container = DependencyContainer()
    container.register("pattern_manager", PatternManager())
    container.register("pattern_discovery", PatternDiscovery())
    set_dependency_container(container)

    from backend_v2.core.dependencies import get_pattern_manager, get_pattern_discovery

    assert get_pattern_manager() is container.resolve("pattern_manager")
    assert get_pattern_discovery() is container.resolve("pattern_discovery")


def test_pattern_repository_persists_namespaces():
    repo = PatternRepository()
    repo.save("PATTERN_LIBRARY", {"scanner": "MOMENTUM"})
    repo.save("FEATURE_IMPORTANCE", {"feature": "volatility"})

    assert repo.list("PATTERN_LIBRARY")
    assert repo.list("FEATURE_IMPORTANCE")
