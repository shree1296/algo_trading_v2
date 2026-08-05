from __future__ import annotations

from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend_v2.api.current_decision_router import router as current_decision_router
from backend_v2.core.current_decision_service import CurrentDecisionService, STATE_MARKET_CLOSED, STATE_SCANNING


class DummyMarketStatusService:
    def __init__(self, market_open: bool) -> None:
        self._market_open = market_open

    def get_market_status(self) -> dict[str, object]:
        return {"market_open": self._market_open, "feed_status": "LIVE"}


def test_current_decision_service_syncs_to_open_market_on_read(monkeypatch) -> None:
    service = CurrentDecisionService()

    monkeypatch.setattr(
        "backend_v2.core.current_decision_service.market_session_status",
        lambda: {"status": "OPEN"},
    )

    service.get_current()

    assert service._state == STATE_SCANNING
    assert service._market_status == "LIVE"


def test_current_decision_service_stays_waiting_when_market_is_closed(monkeypatch) -> None:
    service = CurrentDecisionService()

    monkeypatch.setattr(
        "backend_v2.core.current_decision_service.market_session_status",
        lambda: {"status": "CLOSED"},
    )

    service.get_current()

    assert service._state == STATE_MARKET_CLOSED


def test_current_decision_compat_route_is_available(monkeypatch) -> None:
    monkeypatch.setattr(
        "backend_v2.api.current_decision_router.current_decision_service.get_current",
        lambda: {"state": "WAITING", "action": "WAITING"},
    )

    app = FastAPI()
    app.include_router(current_decision_router, prefix="/api/v1")
    client = TestClient(app)

    response = client.get("/api/v1/current-decision")

    assert response.status_code == 200
    assert response.json()["state"] == "WAITING"
