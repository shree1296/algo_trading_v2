"""Failure tests for order validation and execution gating."""

from __future__ import annotations

from backend_v2.layer9_execution.order_validator import OrderValidator
from backend_v2.layer9_execution.execution_engine import ExecutionEngine


def test_order_validator_rejects_bad_quantity():
    validator = OrderValidator()
    order = {"symbol": "NIFTY", "action": "BUY", "quantity": 0, "expiry": "2026-12-31", "strike": "22000"}

    result = validator.validate(order)

    assert result["passed"] is False
    assert "quantity must be positive" in result["reasons"]


def test_order_validator_rejects_missing_strike_on_index():
    validator = OrderValidator()
    order = {"symbol": "NIFTY", "action": "BUY", "quantity": 1, "expiry": "2026-12-31"}

    result = validator.validate(order)

    assert result["passed"] is False
    assert "missing strike" in result["reasons"]


def test_execution_engine_rejects_invalid_order_before_broker_route():
    engine = ExecutionEngine()
    execution = engine.execute({"symbol": "NIFTY", "action": "BUY", "quantity": 0, "expiry": "2026-12-31", "strike": "22000"})

    assert execution.status == "REJECTED"
    assert execution.order_id is None
    assert execution.metadata["validation"]["passed"] is False
