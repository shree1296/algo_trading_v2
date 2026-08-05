"""Failure tests for risk layer behavior."""

from __future__ import annotations

from backend_v2.core.event_bus import EventBus
from backend_v2.layer8_risk.risk_engine import RiskEngine
from backend_v2.layer8_risk.risk_manager import RiskManager


def test_risk_engine_rejects_missing_symbol():
    risk_engine = RiskEngine()
    result = risk_engine.evaluate({"symbol": "", "action": "BUY"})

    assert result["approved"] is False
    assert result["symbol"] == ""


def test_risk_manager_does_not_publish_when_not_approved():
    bus = EventBus()
    events: list[dict[str, object]] = []
    bus.subscribe("RISK_APPROVED_EVENT", lambda payload: events.append(payload))

    risk_engine = RiskEngine()
    manager = RiskManager(bus=bus, risk_engine=risk_engine)
    manager.initialize()
    manager.handle_signal({"symbol": "", "action": "BUY"})

    assert events == []
