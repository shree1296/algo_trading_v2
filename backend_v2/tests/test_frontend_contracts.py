from fastapi.testclient import TestClient

from backend_v2.core.application import create_app
from backend_v2.layer1_market.market_state import update_live_quote


def build_app():
    return create_app()


def test_market_dashboard_and_expiries_contract() -> None:
    app = build_app()
    with TestClient(app) as client:
        update_live_quote("NIFTY", {"ltp": 25100.0, "volume": 1200, "oi": 5000, "change_oi": 100, "timestamp": 1710000000, "event_timestamp": 1710000000, "received_timestamp": 1710000000})
        update_live_quote("BANKNIFTY", {"ltp": 51800.0, "volume": 900, "oi": 3200, "change_oi": 80, "timestamp": 1710000000, "event_timestamp": 1710000000, "received_timestamp": 1710000000})

        dashboard = client.get("/api/v1/market/dashboard")
        assert dashboard.status_code == 200
        payload = dashboard.json()
        assert payload["nifty"]["symbol"] == "NIFTY"
        assert payload["banknifty"]["symbol"] == "BANKNIFTY"
        assert payload["nifty"]["spot"] == 25100.0
        assert payload["banknifty"]["spot"] == 51800.0
        assert payload["stats"]["algo_locked"] in {True, False}

        nifty_expiries = client.get("/api/v1/market/nifty-expiries")
        assert nifty_expiries.status_code == 200
        assert nifty_expiries.json()["symbol"] == "NIFTY"
        assert isinstance(nifty_expiries.json()["expiries"], list)

        banknifty_expiries = client.get("/api/v1/market/banknifty-expiries")
        assert banknifty_expiries.status_code == 200
        assert banknifty_expiries.json()["symbol"] == "BANKNIFTY"
        assert isinstance(banknifty_expiries.json()["expiries"], list)

        nifty_chain = client.get("/api/v1/market/nifty-option-chain", params={"expiry": "2026-01-01"})
        assert nifty_chain.status_code == 200
        assert nifty_chain.json()["symbol"] == "NIFTY"

        banknifty_chain = client.get("/api/v1/market/banknifty-option-chain", params={"expiry": "2026-01-01"})
        assert banknifty_chain.status_code == 200
        assert banknifty_chain.json()["symbol"] == "BANKNIFTY"


def test_debug_endpoints_contract() -> None:
    app = build_app()
    with TestClient(app) as client:
        stats = client.get("/debug/stats")
        assert stats.status_code == 200
        assert stats.json()["available_capital"] >= 0
        assert stats.json()["data"]["available_capital"] >= 0

        quotes = client.get("/debug/live-quotes")
        assert quotes.status_code == 200
        assert isinstance(quotes.json()["sample"], list)
        assert quotes.json()["count"] >= 0

        orders = client.get("/debug/orders")
        assert orders.status_code == 200
        assert isinstance(orders.json(), list)

        learning = client.get("/debug/ai-learning-page")
        assert learning.status_code == 200
        assert learning.json()["status"] == "success"
        assert learning.json()["learning_quality"]["score"] >= 0
        assert learning.json()["live_progress"]["status"] in {"RUNNING", "READY", "INITIALIZING"}


def test_legacy_websocket_routes_are_available() -> None:
    app = build_app()
    with TestClient(app) as client:
        with client.websocket_connect("/api/v1/ws/market") as websocket:
            first = websocket.receive_json()
            assert first["event_type"] == "connection_established"
