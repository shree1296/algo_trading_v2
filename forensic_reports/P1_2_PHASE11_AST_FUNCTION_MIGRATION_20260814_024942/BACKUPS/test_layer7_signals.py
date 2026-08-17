import pytest
from backend_v2.core.contracts import Signal
from backend_v2.core.dependency_container import DependencyContainer
from backend_v2.core.dependencies import set_dependency_container
from backend_v2.core.event_bus import EventBus
from backend_v2.core.lifecycle import LifecycleManager
from backend_v2.core.registry import ServiceRegistry
from backend_v2.layer0.health_manager import HealthManager
from backend_v2.layer7_signals.confirmation_engine import ConfirmationEngine
from backend_v2.layer7_signals.entry_signal import EntrySignal
from backend_v2.layer7_signals.exit_signal import ExitSignal
from backend_v2.layer7_signals.risk_filter import RiskFilter
from backend_v2.layer7_signals.signal_engine import SignalEngine
from backend_v2.layer7_signals.signal_manager import SignalManager
from backend_v2.layer7_signals.signal_registry import SignalRegistry
from backend_v2.layer7_signals.signal_runtime import SignalRuntime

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
def probability_payload():
    return {'symbol': 'NIFTYCE22000', 'win_probability': 78.0, 'confidence': 82.0, 'probability': 78.0, 'metadata': {'scanner_name': 'momentum_burst', 'pcr': 1.4, 'gamma_proxy': 700000.0, 'max_pain_distance': 120.0, 'spread_pct': 0.9, 'volume': 2500.0, 'oi': 1200.0, 'slippage': 0.3, 'iv': 26.0, 'iv_change': 0.8, 'oi_buildup': 1.2, 'feature_strength': 0.82, 'scanner_strength': 0.79, 'regime': 'MOMENTUM_BULL', 'option_chain_complete': True}}

def test_entry_signal_generates_buy(probability_payload):
    engine = EntrySignal()
    signal = engine.evaluate(probability_payload)
    assert signal.action == 'BUY'

def test_entry_signal_generates_sell():
    engine = EntrySignal()
    payload = {'symbol': 'BANKNIFTY', 'win_probability': 76.0, 'confidence': 80.0, 'metadata': {'pcr': 0.7, 'regime': 'MOMENTUM_BEAR', 'feature_strength': 0.78, 'scanner_strength': 0.74}}
    signal = engine.evaluate(payload)
    assert signal.action == 'SELL'

def test_entry_signal_rejects_low_reward_trade():
    engine = EntrySignal()
    payload = {'symbol': 'NIFTY', 'win_probability': 72.0, 'confidence': 75.0, 'metadata': {'expected_rr': 1.0, 'regime': 'MOMENTUM_BULL', 'feature_strength': 0.8, 'scanner_strength': 0.78}}
    signal = engine.evaluate(payload)
    assert signal.action == 'NEUTRAL'

def test_exit_signal_generates_exit():
    engine = ExitSignal()
    payload = {'symbol': 'NIFTY', 'win_probability': 45.0, 'confidence': 40.0, 'metadata': {'iv_change': -1.2, 'oi_buildup': -0.5}}
    signal = engine.evaluate(payload)
    assert signal.action == 'EXIT'

def test_exit_signal_generates_hold():
    engine = ExitSignal()
    payload = {'symbol': 'NIFTY', 'win_probability': 66.0, 'confidence': 68.0, 'metadata': {'iv_change': 0.4, 'oi_buildup': 0.2}}
    signal = engine.evaluate(payload)
    assert signal.action == 'HOLD'

def test_risk_filter_rejects_low_quality_payload():
    engine = RiskFilter()
    payload = {'symbol': 'NIFTY', 'win_probability': 62.0, 'confidence': 45.0, 'metadata': {'spread_pct': 3.5, 'volume': 300.0, 'oi': 200.0, 'iv_change': -1.2, 'option_chain_complete': False}}
    result = engine.evaluate(payload)
    assert result['passed'] is False

def test_confirmation_engine_requires_alignment():
    engine = ConfirmationEngine()
    payload = {'symbol': 'NIFTY', 'win_probability': 78.0, 'confidence': 80.0, 'metadata': {'feature_strength': 0.8, 'scanner_strength': 0.78, 'pcr': 1.3, 'oi_buildup': 0.8}}
    result = engine.evaluate(payload)
    assert result['passed'] is True

def test_signal_engine_generates_signal(probability_payload, canonical_services):
    engine = canonical_services['signal_engine']
    signal = engine.generate_signal(probability_payload)
    assert isinstance(signal, Signal)
    assert signal.action in {'BUY', 'SELL', 'NEUTRAL', 'EXIT', 'HOLD', 'ROLL'}

def test_signal_manager_subscribes_and_publishes(probability_payload, canonical_services):
    bus = manager.bus
    manager = canonical_services['signal_manager']
    manager.initialize()
    published = []
    bus.subscribe('SIGNAL_GENERATED_EVENT', lambda payload: published.append(payload))
    bus.publish_sync('PROBABILITY_UPDATED_EVENT', probability_payload)
    assert published
    assert isinstance(published[0], Signal)

def test_runtime_initialization_registers_layer7_services():
    lifecycle = LifecycleManager(health_manager=HealthManager(), service_registry=ServiceRegistry(), dependency_container=DependencyContainer())
    result = lifecycle.bootstrap()
    assert result['layer7']['status'] == 'READY'
    assert lifecycle.service_registry.has('signal_manager')
    assert lifecycle.service_registry.has('signal_engine')
    assert lifecycle.service_registry.has('risk_filter')
    assert lifecycle.service_registry.has('confirmation_engine')
    assert lifecycle.service_registry.has('entry_signal')
    assert lifecycle.service_registry.has('exit_signal')

def test_dependency_container_providers(canonical_services, canonical_runtime):
    container = canonical_runtime.dependency_container
    container.register('signal_manager', canonical_services['signal_manager'])
    container.register('signal_engine', canonical_services['signal_engine'])
    set_dependency_container(container)
    from backend_v2.core.dependencies import get_signal_manager, get_signal_engine
    assert get_signal_manager() is container.resolve('signal_manager')
    assert get_signal_engine() is container.resolve('signal_engine')
