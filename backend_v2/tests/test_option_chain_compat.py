from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend_v2.api.option_chain_router import router as option_chain_router
from backend_v2.core import dependencies as deps


class StubAnalyticsService:
    def __init__(self) -> None:
        self.option_chain_cache = {
            "NIFTY": {
                "symbol": "NIFTY",
                "spot": 25000.0,
                "atm": 25000.0,
                "expiry": "2026-01-01",
                "chain": [{"strike": 25000, "ce_ltp": 100.0, "pe_ltp": 90.0}],
                "pcr": 1.2,
                "pcr_sentiment": "BULLISH",
                "max_pain": 24900.0,
                "flow_bias": 0.3,
                "gamma_zones": [{"name": "gamma-1"}],
                "strike_interval": 50,
                "n_strikes": 1,
                "chain_quality": {"quality": "GOOD"},
            },
            "BANKNIFTY": {
                "symbol": "BANKNIFTY",
                "spot": 52000.0,
                "atm": 52000.0,
                "expiry": "2026-01-01",
                "chain": [{"strike": 52000, "ce_ltp": 200.0, "pe_ltp": 180.0}],
                "pcr": 1.5,
                "pcr_sentiment": "BULLISH",
                "max_pain": 51800.0,
                "flow_bias": 0.4,
                "gamma_zones": [{"name": "gamma-2"}],
                "strike_interval": 100,
                "n_strikes": 1,
                "chain_quality": {"quality": "GOOD"},
            },
        }
        self.latest_snapshot = None


class StubOptionChainManager:
    def __init__(self) -> None:
        self.analytics_service = StubAnalyticsService()


class StubMarketMemoryRepository:
    def __init__(self) -> None:
        self._storage = {
            "OPTION_CHAIN_HISTORY": [{"event_type": "OPTION_CHAIN_UPDATED_EVENT", "payload": {"symbol": "NIFTY"}}]
        }

    def list(self, namespace: str):
        return self._storage.get(namespace, [])


def setup_app():
    app = FastAPI()
    app.include_router(option_chain_router, prefix="/api/v1")

    app.dependency_overrides[deps.get_option_chain_manager] = lambda: StubOptionChainManager()
    app.dependency_overrides[deps.get_market_memory_repository] = lambda: StubMarketMemoryRepository()
    return app


def test_option_chain_compat_endpoints():
    app = setup_app()
    client = TestClient(app)

    analytics = client.get("/api/v1/option-chain/analytics")
    assert analytics.status_code == 200
    payload = analytics.json()
    assert payload["layer"] == 3
    assert payload["nifty"]["symbol"] == "NIFTY"
    assert payload["banknifty"]["symbol"] == "BANKNIFTY"

    nifty = client.get("/api/v1/market/nifty-option-chain")
    assert nifty.status_code == 200
    nifty_payload = nifty.json()
    assert nifty_payload["symbol"] == "NIFTY"
    assert nifty_payload["spot"] == 25000.0

    banknifty = client.get("/api/v1/market/banknifty-option-chain")
    assert banknifty.status_code == 200
    banknifty_payload = banknifty.json()
    assert banknifty_payload["symbol"] == "BANKNIFTY"
    assert banknifty_payload["spot"] == 52000.0

    history = client.get("/api/v1/option-chain/history?limit=5")
    assert history.status_code == 200
    history_payload = history.json()
    assert history_payload["total"] == 1
    assert history_payload["history"][0]["symbol"] == "NIFTY"
