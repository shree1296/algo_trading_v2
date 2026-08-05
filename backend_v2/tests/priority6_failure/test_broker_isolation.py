"""Tests that broker interactions are isolated behind mocks and do not require live broker connectivity."""

from __future__ import annotations

from backend_v2.layer9_execution.broker_router import BrokerRouter


class SimulatedBrokerRouter(BrokerRouter):
    def __init__(self) -> None:
        super().__init__(broker_client=None)
        self._broker_client_initialized = True
        self._broker_client = None


def test_broker_router_simulator_mode_returns_submission():
    router = SimulatedBrokerRouter()
    order = {"symbol": "NIFTY", "action": "BUY", "quantity": 1}

    result = router.route(order)

    assert result["status"] == "SUBMITTED"
    assert result["broker"] == "zerodha_simulator"
    assert result["order_id"].startswith("sim-order-")


def test_broker_router_returns_rejected_for_hold_action():
    router = BrokerRouter()
    result = router.route({"symbol": "NIFTY", "action": "HOLD", "quantity": 0})

    assert result["status"] == "REJECTED"
    assert result["reason"] == "hold action"
