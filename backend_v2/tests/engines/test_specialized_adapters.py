"""Unit tests for the specialized engine adapters."""

from backend_v2.engines.adapters import (
    ExecutionAdapter,
    MarketAdapter,
    ProbabilityAdapter,
    RiskAdapter,
)


def test_market_adapter_metadata():
    a = MarketAdapter()
    assert a.engine_id == "ENG.MARKET.DATA"
    assert a.layer == "layer1_market"
    assert a.runtime_class == "ingest"


def test_market_adapter_normalizes_tick():
    a = MarketAdapter()
    out = a.process({"symbol": "NIFTY", "last_price": 22000, "timestamp": "t1"})
    assert out["market_tick"]["symbol"] == "NIFTY"
    assert out["market_tick"]["ltp"] == 22000
    assert out["market_tick"]["ts"] == "t1"
    assert out["tick_count"] == 1


def test_market_adapter_counts_ticks():
    a = MarketAdapter()
    a.process({"symbol": "NIFTY", "ltp": 1})
    a.process({"symbol": "NIFTY", "ltp": 2})
    assert a.health()["ticks_seen"] == 2


def test_probability_adapter_metadata():
    a = ProbabilityAdapter()
    assert a.engine_id == "ENG.PROBABILITY"
    assert a.runtime_class == "compute"


def test_probability_adapter_surfaces_outputs():
    a = ProbabilityAdapter()
    out = a.process({"probability": 0.75, "confidence": 0.8, "expected_value": 1.2})
    assert out["probability"] == 0.75
    assert out["confidence"] == 0.8
    assert out["expected_value"] == 1.2
    assert a.health()["has_last"] is True


def test_risk_adapter_metadata():
    a = RiskAdapter()
    assert a.engine_id == "ENG.RISK"
    assert a.runtime_class == "decision"


def test_risk_adapter_surfaces_decisions():
    a = RiskAdapter()
    out = a.process({"approved": True, "position_size": 10, "stop_loss": 5})
    assert out["approved"] is True
    assert out["position_size"] == 10
    assert out["stop_loss"] == 5


def test_execution_adapter_metadata():
    a = ExecutionAdapter()
    assert a.engine_id == "ENG.EXECUTION"
    assert a.runtime_class == "broker"


def test_execution_adapter_submits_order():
    a = ExecutionAdapter()
    out = a.process({"order_id": "O1", "symbol": "NIFTY", "qty": 5})
    assert out["order_id"] == "O1"
    assert out["submitted"] is True


def test_execution_adapter_counts_orders():
    a = ExecutionAdapter()
    a.process({"order_id": "O1"})
    a.process({"order_id": "O2"})
    assert a.health()["orders_submitted"] == 2
