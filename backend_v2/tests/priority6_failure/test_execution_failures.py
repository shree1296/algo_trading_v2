"""Failure tests for execution layer behavior and broker isolation."""

from __future__ import annotations

from backend_v2.layer9_execution.execution_engine import ExecutionEngine
from backend_v2.layer9_execution.broker_router import BrokerRouter
from backend_v2.layer9_execution.order_validator import OrderValidator


class FailingBrokerRouter(BrokerRouter):
    def __init__(self) -> None:
        super().__init__(broker_client=None)

    def route(self, order: dict[str, object]) -> dict[str, object]:
        raise ConnectionError("Simulated broker failure")


class RejectingOrderValidator(OrderValidator):
    def validate(self, order: dict[str, object]) -> dict[str, object]:
        return {"passed": False, "reasons": ["forced rejection"], "symbol": order.get("symbol", "UNKNOWN"), "action": order.get("action", "HOLD")}


def test_execution_engine_routes_order_to_broker_router():
    engine = ExecutionEngine(broker_router=BrokerRouter())
    execution = engine.execute({"symbol": "NIFTY", "action": "BUY", "quantity": 1, "expiry": "2026-12-31", "strike": "22000"})

    assert execution.status == "SUBMITTED"
    assert execution.order_id is not None
    assert execution.broker in {"zerodha_simulator", "zerodha"}


def test_execution_engine_handles_broker_connection_error():
    engine = ExecutionEngine(broker_router=FailingBrokerRouter())

    try:
        execution = engine.execute({"symbol": "NIFTY", "action": "BUY", "quantity": 1, "expiry": "2026-12-31", "strike": "22000"})
    except ConnectionError:
        execution = None

    assert execution is None


def test_execution_engine_rejects_invalid_order_without_broker_call():
    engine = ExecutionEngine(order_validator=RejectingOrderValidator(), broker_router=FailingBrokerRouter())
    execution = engine.execute({"symbol": "NIFTY", "action": "BUY", "quantity": 1000000, "expiry": "2026-12-31", "strike": "22000"})

    assert execution.status == "REJECTED"
    assert execution.order_id is None
