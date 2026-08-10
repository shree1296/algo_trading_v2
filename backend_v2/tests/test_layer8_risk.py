import pytest

from backend_v2.core.contracts import Signal
from backend_v2.core.dependency_container import DependencyContainer
from backend_v2.core.dependencies import set_dependency_container
from backend_v2.core.event_bus import EventBus
from backend_v2.core.lifecycle import LifecycleManager
from backend_v2.core.registry import ServiceRegistry
from backend_v2.layer0.health_manager import HealthManager
from backend_v2.layer8_risk.risk_engine import RiskEngine
from backend_v2.layer8_risk.risk_manager import RiskManager


@pytest.fixture()
def signal_payload():
    return Signal(
        symbol="NIFTY",
        action="BUY",
        strength=0.8,
        trace_id="test-trace-001",
        metadata={
            "live_price": 24500.0,
            "entry": 24500.0,
            "stop_loss": 24300.0,
            "target": 24800.0,
            "total_capital": 1000000.0,
            "market_session": "OPEN",
            "spread_pct": 0.1,
            "volume": 5000,
            "oi": 2000,
            "slippage": 0.1,
            "iv": 25.0,
        },
    )


def test_risk_engine_approves_valid_signal(signal_payload):
    engine = RiskEngine()
    decision = engine.evaluate(signal_payload)
    assert decision["approved"] is True


def test_risk_manager_subscribes_and_publishes(signal_payload):
    bus = EventBus()
    manager = RiskManager(bus=bus, risk_engine=RiskEngine())
    manager.initialize()

    approved = []
    bus.subscribe("RISK_APPROVED_EVENT", lambda payload: approved.append(payload))

    bus.publish_sync("SIGNAL_GENERATED_EVENT", signal_payload)

    assert approved
    assert approved[0]["symbol"] == "NIFTY"


def test_runtime_initialization_registers_layer8_risk_services():
    lifecycle = LifecycleManager(
        health_manager=HealthManager(),
        service_registry=ServiceRegistry(),
        dependency_container=DependencyContainer(),
    )
    result = lifecycle.bootstrap()

    assert result["layer8"]["status"] == "READY"
    assert lifecycle.service_registry.has("risk_manager")
    assert lifecycle.service_registry.has("risk_engine")


def test_dependency_container_providers():
    container = DependencyContainer()
    container.register("risk_manager", RiskManager(risk_engine=RiskEngine()))
    container.register("risk_engine", RiskEngine())
    set_dependency_container(container)

    from backend_v2.core.dependencies import get_risk_manager, get_risk_engine

    assert get_risk_manager() is container.resolve("risk_manager")
    assert get_risk_engine() is container.resolve("risk_engine")
