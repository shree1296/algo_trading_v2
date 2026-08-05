import pytest

from backend_v2.core.dependency_container import DependencyContainer
from backend_v2.core.dependencies import set_dependency_container
from backend_v2.core.event_bus import EventBus
from backend_v2.core.lifecycle import LifecycleManager
from backend_v2.core.registry import ServiceRegistry
from backend_v2.layer0.health_manager import HealthManager
from backend_v2.layer11_analytics.accuracy_engine import AccuracyEngine
from backend_v2.layer11_analytics.analytics_manager import AnalyticsManager
from backend_v2.layer11_analytics.analytics_runtime import AnalyticsRuntime
from backend_v2.layer11_analytics.calibration_engine import CalibrationEngine
from backend_v2.layer11_analytics.scanner_metrics import ScannerMetrics
from backend_v2.layer11_analytics.statistics import StatisticsEngine
from backend_v2.storage.analytics_repository import AnalyticsRepository


def test_accuracy_engine_computes_metrics():
    engine = AccuracyEngine()
    metrics = engine.evaluate(
        [
            {"prediction_id": "p1", "predicted_probability": 0.8, "expected_direction": "UP", "outcome": "UP"},
            {"prediction_id": "p2", "predicted_probability": 0.2, "expected_direction": "DOWN", "outcome": "UP"},
            {"prediction_id": "p3", "predicted_probability": 0.7, "expected_direction": "UP", "outcome": "DOWN"},
        ]
    )
    assert metrics["accuracy"] > 0
    assert metrics["precision"] >= 0
    assert metrics["recall"] >= 0
    assert metrics["f1"] >= 0
    assert metrics["confusion_matrix"]["tp"] >= 0


def test_calibration_engine_computes_buckets():
    engine = CalibrationEngine()
    buckets = engine.evaluate(
        [
            {"predicted_probability": 0.1, "outcome": "UP"},
            {"predicted_probability": 0.1, "outcome": "DOWN"},
            {"predicted_probability": 0.9, "outcome": "UP"},
        ]
    )
    assert buckets["bucket_count"] >= 1
    assert buckets["ece"] >= 0


def test_scanner_metrics_computes_scanner_accuracy():
    engine = ScannerMetrics()
    metrics = engine.evaluate(
        [
            {"scanner": "MOMENTUM", "predicted_probability": 0.8, "outcome": "UP"},
            {"scanner": "BREAKOUT", "predicted_probability": 0.2, "outcome": "DOWN"},
        ]
    )
    assert metrics["scanner_count"] == 2
    assert metrics["scanner_accuracy"]["MOMENTUM"] >= 0


def test_statistics_engine_computes_stats():
    engine = StatisticsEngine()
    stats = engine.evaluate([0.2, 0.4, 0.6, 0.8])
    assert stats["mean"] == 0.5
    assert stats["median"] == 0.5
    assert stats["variance"] >= 0


def test_analytics_manager_updates_and_publishes_event():
    bus = EventBus()
    repo = AnalyticsRepository()
    manager = AnalyticsManager(bus=bus, repository=repo)
    manager.initialize()

    published = []
    bus.subscribe("ANALYTICS_UPDATED_EVENT", lambda payload: published.append(payload))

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
        },
    )

    assert published
    assert repo.list("AI_ANALYTICS")


def test_runtime_initialization_registers_layer11_services():
    lifecycle = LifecycleManager(
        health_manager=HealthManager(),
        service_registry=ServiceRegistry(),
        dependency_container=DependencyContainer(),
    )
    result = lifecycle.bootstrap()

    assert result["layer11"]["status"] == "READY"
    assert lifecycle.service_registry.has("analytics_manager")
    assert lifecycle.service_registry.has("accuracy_engine")
    assert lifecycle.service_registry.has("calibration_engine")


def test_dependency_container_providers():
    container = DependencyContainer()
    container.register("analytics_manager", AnalyticsManager())
    container.register("accuracy_engine", AccuracyEngine())
    set_dependency_container(container)

    from backend_v2.core.dependencies import get_analytics_manager, get_accuracy_engine

    assert get_analytics_manager() is container.resolve("analytics_manager")
    assert get_accuracy_engine() is container.resolve("accuracy_engine")
