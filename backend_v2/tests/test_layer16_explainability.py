from __future__ import annotations

from threading import RLock
from typing import Any

from backend_v2.core.dependency_container import DependencyContainer
from backend_v2.core.event_bus import EventBus
from backend_v2.core.lifecycle import LifecycleManager
from backend_v2.core.registry import ServiceRegistry
from backend_v2.layer0.health_manager import HealthManager

from backend_v2.layer16_explainability.explainability_engine import ExplainabilityEngine
from backend_v2.layer16_explainability.explanation_manager import ExplanationManager
from backend_v2.layer16_explainability.explanation_runtime import ExplanationRuntime
from backend_v2.storage.explanation_repository import ExplanationRepository
from backend_v2.layer16_explainability.feature_attribution import FeatureAttribution
from backend_v2.layer16_explainability.confidence_explainer import ConfidenceExplainer
from backend_v2.layer16_explainability.prediction_trace import PredictionTrace
from backend_v2.layer16_explainability.decision_summary import DecisionSummary


def test_lifecycle_initializes_layer16_explainability_services():
    lifecycle = LifecycleManager(
        health_manager=HealthManager(),
        service_registry=ServiceRegistry(),
        dependency_container=DependencyContainer(),
    )
    result = lifecycle.bootstrap()

    assert result["layer16"]["status"] == "READY"
    assert lifecycle.service_registry.has("explanation_manager")
    assert lifecycle.service_registry.has("explainability_engine")
    assert lifecycle.service_registry.has("explanation_runtime")
    assert lifecycle.service_registry.has("explanation_repository")


def test_dependency_container_explainability_providers():
    container = DependencyContainer()
    repository = ExplanationRepository()
    engine = ExplainabilityEngine()
    manager = ExplanationManager(engine=engine, repository=repository, bus=EventBus())
    runtime = ExplanationRuntime(manager=manager)

    container.register("explanation_repository", repository)
    container.register("explainability_engine", engine)
    container.register("explanation_manager", manager)
    container.register("explanation_runtime", runtime)

    from backend_v2.core.dependencies import (
        get_explainability_engine,
        get_explanation_manager,
        get_prediction_trace,
        get_confidence_explainer,
        get_feature_attribution,
        get_decision_summary,
    )

    from backend_v2.core.dependencies import set_dependency_container

    set_dependency_container(container)

    assert get_explainability_engine() is engine
    assert get_explanation_manager() is manager
    assert get_prediction_trace() is not None
    assert get_confidence_explainer() is not None
    assert get_feature_attribution() is not None
    assert get_decision_summary() is not None


def test_engine_and_repository_and_event_publish():
    bus = EventBus()
    repository = ExplanationRepository()
    engine = ExplainabilityEngine()
    manager = ExplanationManager(engine=engine, repository=repository, bus=bus)
    published: list[Any] = []

    bus.subscribe("EXPLANATION_READY_EVENT", lambda payload: published.append(payload))

    sample_signal = {
        "symbol": "NIFTY",
        "action": "BUY",
        "probability": 87.0,
        "confidence": 87.0,
        "metadata": {"scanner_name": "smart_scanner_v3", "momentum": 0.8, "oi_change": 1200},
    }

    report = manager.generate(sample_signal)
    assert report is not None
    assert repository.get_latest("AI_EXPLANATION") is not None
    assert repository.get_latest("FEATURE_IMPORTANCE") is not None
    assert repository.get_latest("PREDICTION_TRACE") is not None
    assert repository.get_latest("CONFIDENCE_EXPLANATION") is not None
    assert published, "EXPLANATION_READY_EVENT should have been published"


def test_thread_safety_of_manager():
    from concurrent.futures import ThreadPoolExecutor

    bus = EventBus()
    repository = ExplanationRepository()
    engine = ExplainabilityEngine()
    manager = ExplanationManager(engine=engine, repository=repository, bus=bus)

    sample_signal = {
        "symbol": "NIFTY",
        "action": "BUY",
        "probability": 87.0,
        "confidence": 87.0,
        "metadata": {"scanner_name": "smart_scanner_v3", "momentum": 0.8, "oi_change": 1200},
    }

    def task():
        manager.generate(sample_signal)

    with ThreadPoolExecutor(max_workers=5) as ex:
        futures = [ex.submit(task) for _ in range(10)]
        for f in futures:
            f.result()

    assert len(repository.list("AI_EXPLANATION")) >= 10


def test_decision_summary_handles_missing_action_without_crashing() -> None:
    summary = DecisionSummary().summarize(
        {"symbol": "NIFTY", "action": None, "probability": 74.0, "risk": "PASS"},
        {"confidence": 80.0},
    )

    assert summary["action"] == "HOLD"
    assert summary["summary"].startswith("HOLD NIFTY")


def test_get_current_reasoning_uses_not_available_when_backend_owner_missing(monkeypatch):
    import backend_v2.core.dependencies as dependencies

    def fail_dependency(_name: str = ""):
        raise RuntimeError("missing backend owner")

    monkeypatch.setattr(dependencies, "get_strategy_engine", lambda: (_ for _ in ()).throw(RuntimeError("missing")))
    monkeypatch.setattr(dependencies, "get_pattern_discovery", lambda: (_ for _ in ()).throw(RuntimeError("missing")))
    monkeypatch.setattr(dependencies, "get_market_context", lambda: (_ for _ in ()).throw(RuntimeError("missing")))
    monkeypatch.setattr(dependencies, "get_learning_manager", lambda: (_ for _ in ()).throw(RuntimeError("missing")))

    engine = ExplainabilityEngine()
    engine.confidence_explainer.explain = lambda payload: {}
    reasoning = engine.get_current_reasoning({
        "action": "BUY_CALL",
        "probability": 82.0,
        "confidence": 79.0,
        "risk": "PASS",
        "institutionalReasons": [],
        "state": "ACTIVE",
    })

    assert reasoning["pattern"] == "Not Available"
    assert reasoning["regime"] == "Not Available"
    assert reasoning["recommendation"] == "Not Available"
    assert reasoning["historical_accuracy"] == "Not Available"
    assert reasoning["strategy_statistics"] == "Not Available"
    assert reasoning["confidence_drivers"] == ["Not Available"]


def test_get_current_reasoning_returns_backend_owned_values(monkeypatch):
    import backend_v2.core.dependencies as dependencies

    class FakeStrategyEngine:
        def get_current_strategy(self):
            return {"name": "Momentum Breakout", "statistics": {"win_rate": 0.62, "sample_size": 41}}

        def get_recommendation(self, decision):
            return {"recommendation": "Hold for pullback"}

    class FakePatternDiscovery:
        def detect(self, payload):
            return {"pattern": "Bull Flag"}

    class FakeMarketContext:
        def get_regime(self):
            return {"regime": "Bullish"}

    class FakeLearningManager:
        def get_accuracy_metrics(self):
            return {"overall_accuracy": 0.74}

    monkeypatch.setattr(dependencies, "get_strategy_engine", lambda: FakeStrategyEngine())
    monkeypatch.setattr(dependencies, "get_pattern_discovery", lambda: FakePatternDiscovery())
    monkeypatch.setattr(dependencies, "get_market_context", lambda: FakeMarketContext())
    monkeypatch.setattr(dependencies, "get_learning_manager", lambda: FakeLearningManager())

    engine = ExplainabilityEngine()
    reasoning = engine.get_current_reasoning({
        "action": "BUY_CALL",
        "probability": 84.0,
        "confidence": 81.0,
        "risk": "PASS",
        "institutionalReasons": [],
        "state": "ACTIVE",
    })

    assert reasoning["strategy"] == "Momentum Breakout"
    assert reasoning["pattern"] == "Bull Flag"
    assert reasoning["regime"] == "Bullish"
    assert reasoning["recommendation"] == "Hold for pullback"
    assert reasoning["historical_accuracy"] == 0.74
    assert reasoning["strategy_statistics"] == {"win_rate": 0.62, "sample_size": 41}
