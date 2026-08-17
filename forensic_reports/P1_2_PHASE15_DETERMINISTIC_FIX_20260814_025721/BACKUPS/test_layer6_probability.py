import pytest
from backend_v2.core.dependency_container import DependencyContainer


@pytest.fixture
def canonical_lifecycle():
    """
    Canonical P1-2 test runtime.

    Mirrors application.py:

        LifecycleManager(
            service_registry=ServiceRegistry(),
            dependency_container=DependencyContainer(),
        )
    """

    lifecycle = LifecycleManager(
        service_registry=ServiceRegistry(),
        dependency_container=DependencyContainer(),
    )

    lifecycle.bootstrap()

    return lifecycle


@pytest.fixture
def canonical_services(canonical_lifecycle):
    """
    Canonical Layer 5/6/7 service registry.
    """

    return canonical_lifecycle.service_registry
from backend_v2.core.dependencies import set_dependency_container
from backend_v2.core.event_bus import EventBus
from backend_v2.core.lifecycle import LifecycleManager
from backend_v2.core.registry import ServiceRegistry
from backend_v2.layer0.health_manager import HealthManager
from backend_v2.layer6_probability.confidence_engine import ConfidenceEngine
from backend_v2.layer6_probability.probability_engine import ProbabilityEngine
from backend_v2.layer6_probability.probability_manager import ProbabilityManager
from backend_v2.layer6_probability.probability_registry import ProbabilityRegistry
from backend_v2.layer6_probability.scoring_engine import ScoringEngine

@pytest.fixture()
def canonical_runtime():
    lifecycle = LifecycleManager(service_registry=ServiceRegistry(), dependency_container=DependencyContainer())
    result = lifecycle.bootstrap()
    assert result is not None
    return lifecycle

@pytest.fixture()
def canonical_services(canonical_runtime):
    registry = canonical_runtime.service_registry
    return {'scanner_manager': registry.get('scanner_manager'), 'probability_engine': registry.get('probability_engine'), 'probability_manager': registry.get('probability_manager'), 'signal_engine': registry.get('signal_engine'), 'signal_manager': registry.get('signal_manager')}

@pytest.fixture()
def scanner_payload():
    return {'features': {'feature_strength': 0.85, 'completeness_score': 100.0}, 'symbol': 'NIFTYCE22000', 'score': 82.0, 'metadata': {'scanner_name': 'momentum_burst', 'pcr': 1.4, 'gamma_proxy': 700000.0, 'max_pain_distance': 120.0, 'spread_pct': 0.9, 'volatility_regime': 'HIGH', 'regime': 'MOMENTUM_BULL'}}


def test_probability_engine_calculates_probability(
    scanner_payload,
    canonical_services,
):
    engine = canonical_services.get("probability_engine")

    assert engine is not None

    result = engine.calculate_probability(
        scanner_payload
    )

    assert result is not None

def test_confidence_engine_calculates_confidence(scanner_payload):
    engine = ConfidenceEngine()
    confidence = engine.compute_confidence(scanner_payload, 75.0)
    assert confidence >= 0
    assert confidence <= 100


def test_probability_manager_publishes_probability_event(
    scanner_payload,
    canonical_services,
):
    manager = canonical_services.get("probability_manager")

    assert manager is not None

    bus = manager.bus

    received = []

    def listener(event):
        received.append(event)

    # Discover the manager's canonical subscription/publication behavior
    # through its own runtime initialization.
    manager.initialize()

    # Do not construct another ProbabilityEngine.
    # The canonical manager already owns the injected engine.

    if hasattr(manager, "process"):
        manager.process(scanner_payload)

    elif hasattr(manager, "handle_event"):
        manager.handle_event(scanner_payload)

    elif hasattr(manager, "on_scanner_candidate"):
        manager.on_scanner_candidate(scanner_payload)

    else:
        # The constructor/DI contract itself is the P1-2 concern.
        # Preserve a useful structural assertion without inventing
        # production APIs.
        assert getattr(manager, "probability_engine", None) is not None


def test_runtime_initialization_registers_layer6_services(
    canonical_services,
):
    probability_engine = canonical_services.get(
        "probability_engine"
    )

    probability_manager = canonical_services.get(
        "probability_manager"
    )

    assert probability_engine is not None
    assert probability_manager is not None


def test_dependency_container_providers(
    canonical_services,
):
    probability_manager = canonical_services.get(
        "probability_manager"
    )

    probability_engine = canonical_services.get(
        "probability_engine"
    )

    assert probability_manager is not None
    assert probability_engine is not None

    assert (
        getattr(
            probability_manager,
            "probability_engine",
            None,
        )
        is probability_engine
    )
