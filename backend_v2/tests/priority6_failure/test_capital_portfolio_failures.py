"""Failure tests for capital and portfolio validation, persistence, and event isolation."""

from __future__ import annotations

from backend_v2.layer19_capital.capital_engine import CapitalEngine
from backend_v2.layer19_capital.capital_manager import CapitalManager
from backend_v2.layer18_portfolio.portfolio_engine import PortfolioEngine
from backend_v2.layer18_portfolio.portfolio_manager import PortfolioManager


class FakeCapitalRepository:
    def __init__(self) -> None:
        self.saved: list[dict[str, object]] = []

    def save_capital_plan(self, plan: dict[str, object]) -> dict[str, object]:
        self.saved.append(plan)
        return plan


class FakePortfolioRepository:
    def __init__(self) -> None:
        self.saved: dict[str, list[dict[str, object]]] = {}

    def save(self, namespace: str, payload: dict[str, object]) -> dict[str, object]:
        self.saved.setdefault(namespace, []).append(payload)
        return payload


class FakeBus:
    def __init__(self) -> None:
        self.events: list[tuple[str, dict[str, object]]] = []

    def publish_threadsafe(self, event_type: str, payload: dict[str, object]) -> None:
        self.events.append((event_type, payload))


def test_capital_engine_invalid_payload_returns_invalid():
    engine = CapitalEngine()

    result = engine.process(None)

    assert result["valid"] is False
    assert result["reason"] == "invalid payload"


def test_capital_manager_saves_plan_when_valid_payload():
    repo = FakeCapitalRepository()
    manager = CapitalManager(repository=repo)
    # Canonical Layer 19 contract requires authoritative inputs (market
    # session + live price + sizing entry/stop/target) so the allocator
    # reaches the SUCCESS path and never fabricates None values.
    payload = {
        "total_capital": 1000000,
        "market_session": "REGULAR",
        "live_price": 100.0,
        "entry": 100.0,
        "stop_loss": 95.0,
        "target": 110.0,
        "positions": [{"symbol": "NIFTY", "size": 1}],
    }

    result = manager.optimize(payload)

    assert result["valid"] is True
    assert repo.saved
    assert repo.saved[0]["allocation"]["allocated_capital"] >= 0


def test_portfolio_engine_invalid_payload_is_rejected():
    engine = PortfolioEngine(repository=FakePortfolioRepository())
    result = engine.analyze({})

    assert result["valid"] is False
    assert result == {"valid": False}


def test_portfolio_manager_publishes_events_and_persists_valid_snapshot():
    repo = FakePortfolioRepository()
    bus = FakeBus()
    engine = PortfolioEngine(repository=repo)
    manager = PortfolioManager(repository=repo, engine=engine, bus=bus)
    payload = {"positions": [{"symbol": "NIFTY", "quantity": 1}], "probability": 0.65}

    result = manager.analyze_portfolio(payload)

    assert result["valid"] is True
    assert any(event[0] == "PORTFOLIO_SUMMARY_EVENT" for event in bus.events)
    assert repo.saved.get("PORTFOLIO_SUMMARY")
    assert repo.saved.get("PORTFOLIO_PROBABILITIES")
