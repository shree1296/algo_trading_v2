import pytest
from backend_v2.core.dependency_container import DependencyContainer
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

def test_probability_engine_calculates_probability(scanner_payload, canonical_services):
    engine = canonical_services['probability_engine']
    result = engine.score_candidate(scanner_payload)
    assert result['win_probability'] >= 0
    assert result['loss_probability'] >= 0
    assert result['confidence'] >= 0

def test_confidence_engine_calculates_confidence(scanner_payload):
    engine = ConfidenceEngine()
    confidence = engine.compute_confidence(scanner_payload, 75.0)
    assert confidence >= 0
    assert confidence <= 100

def test_probability_manager_publishes_probability_event(scanner_payload, canonical_services):
    bus = manager.bus
    manager = canonical_services['probability_manager']
    manager.initialize()
    published = []
    bus.subscribe('PROBABILITY_UPDATED_EVENT', lambda payload: published.append(payload))
    bus.publish_sync('SCANNER_CANDIDATE_EVENT', scanner_payload)
    assert published
    assert published[0]['symbol'] == 'NIFTYCE22000'

def test_runtime_initialization_registers_layer6_services():
    lifecycle = LifecycleManager(health_manager=HealthManager(), service_registry=ServiceRegistry(), dependency_container=DependencyContainer())
    result = lifecycle.bootstrap()
    assert result['layer6']['status'] == 'READY'
    assert lifecycle.service_registry.has('probability_engine')
    assert lifecycle.service_registry.has('probability_manager')
    assert lifecycle.service_registry.has('confidence_engine')
    assert lifecycle.service_registry.has('scoring_engine')
    assert lifecycle.service_registry.has('probability_registry')

def test_dependency_container_providers(canonical_services, canonical_runtime):
    container = canonical_runtime.dependency_container
    container.register('probability_manager', canonical_services['probability_manager'])
    container.register('probability_engine', canonical_services['probability_engine'])
    container.register('confidence_engine', ConfidenceEngine())
    set_dependency_container(container)
    from backend_v2.core.dependencies import get_probability_manager, get_probability_engine, get_confidence_engine
    assert get_probability_manager() is container.resolve('probability_manager')
    assert get_probability_engine() is container.resolve('probability_engine')
    assert get_confidence_engine() is container.resolve('confidence_engine')
