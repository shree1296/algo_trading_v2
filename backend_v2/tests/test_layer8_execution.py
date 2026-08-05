import pytest

from backend_v2.core.contracts import Execution, Signal
from backend_v2.core.dependency_container import DependencyContainer
from backend_v2.core.dependencies import set_dependency_container
from backend_v2.core.event_bus import EventBus
from backend_v2.core.lifecycle import LifecycleManager
from backend_v2.core.registry import ServiceRegistry
from backend_v2.layer0.health_manager import HealthManager
from backend_v2.layer9_execution.execution_engine import ExecutionEngine
from backend_v2.layer9_execution.execution_manager import ExecutionManager
from backend_v2.layer9_execution.execution_registry import ExecutionRegistry
from backend_v2.layer9_execution.execution_runtime import ExecutionRuntime
from backend_v2.layer9_execution.order_builder import OrderBuilder
from backend_v2.layer9_execution.broker_router import BrokerRouter
from backend_v2.layer9_execution.order_validator import OrderValidator
from backend_v2.layer9_execution.slippage_engine import SlippageEngine


@pytest.fixture()
def signal_payload():
    return Signal(symbol="NIFTY", action="BUY", strength=0.8)


def test_order_builder_builds_market_order(signal_payload):
    builder = OrderBuilder()
    order = builder.build(signal_payload, quantity=2, strike="22000", expiry="2026-07-02")
    assert order["action"] == "BUY"
    assert order["quantity"] == 2


def test_order_validator_accepts_valid_order():
    validator = OrderValidator()
    order = {"symbol": "NIFTY", "action": "BUY", "quantity": 10, "expiry": "2026-07-02", "strike": "22000"}
    result = validator.validate(order)
    assert result["passed"] is True


def test_slippage_engine_calculates_metrics():
    engine = SlippageEngine()
    result = engine.calculate({"symbol": "NIFTY"}, 100.0, 101.0, 0.2)
    assert result["slippage_pct"] > 0


def test_router_routes_to_broker():
    router = BrokerRouter()
    result = router.route({"symbol": "NIFTY", "action": "BUY", "quantity": 1})
    assert result["status"] == "SUBMITTED"


def test_execution_engine_executes_signal(signal_payload):
    engine = ExecutionEngine()
    result = engine.execute(signal_payload, quantity=2, strike="22000", expiry="2026-07-02")
    assert isinstance(result, Execution)
    assert result.symbol == "NIFTY"


def test_execution_manager_subscribes_and_publishes(signal_payload):
    bus = EventBus()
    manager = ExecutionManager(bus=bus)
    manager.initialize()

    published = []
    bus.subscribe("ORDER_EXECUTED_EVENT", lambda payload: published.append(payload))

    bus.publish_sync("RISK_APPROVED_EVENT", {"symbol": "NIFTY", "action": "BUY", "approved": True})

    assert published
    assert isinstance(published[0], Execution)


def test_runtime_initialization_registers_layer9_services():
    lifecycle = LifecycleManager(
        health_manager=HealthManager(),
        service_registry=ServiceRegistry(),
        dependency_container=DependencyContainer(),
    )
    result = lifecycle.bootstrap()

    assert result["layer9"]["status"] == "READY"
    assert lifecycle.service_registry.has("execution_manager")
    assert lifecycle.service_registry.has("execution_engine")
    assert lifecycle.service_registry.has("order_builder")
    assert lifecycle.service_registry.has("order_validator")
    assert lifecycle.service_registry.has("broker_router")
    assert lifecycle.service_registry.has("slippage_engine")
    assert lifecycle.service_registry.has("execution_monitor")


def test_dependency_container_providers():
    container = DependencyContainer()
    container.register("execution_manager", ExecutionManager())
    container.register("execution_engine", ExecutionEngine())
    set_dependency_container(container)

    from backend_v2.core.dependencies import get_execution_manager, get_execution_engine

    assert get_execution_manager() is container.resolve("execution_manager")
    assert get_execution_engine() is container.resolve("execution_engine")
