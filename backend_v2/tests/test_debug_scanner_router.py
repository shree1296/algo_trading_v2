from fastapi.testclient import TestClient

from backend_v2.api.debug_router import router
from backend_v2.layer5_scanners.scanner_manager import ScannerManager
from backend_v2.core import dependencies as deps


def test_debug_scanner_reports_pipeline_stages(monkeypatch):
    manager = ScannerManager()
    monkeypatch.setattr("backend_v2.api.debug_router._get_scanner_manager", lambda: manager)

    app = None
    try:
        from fastapi import FastAPI

        app = FastAPI()
        app.include_router(router)
        client = TestClient(app)

        manager.initialize()
        manager.handle_feature_vector(
            {
                "symbol": "NIFTY26JUL24500CE",
                "features": {
                    "symbol": "NIFTY26JUL24500CE",
                    "volume_acceleration": 10.0,
                    "price_acceleration": 10.0,
                    "oi_acceleration": 10.0,
                    "feature_strength": 1.0,
                    "sentiment_score": 1.0,
                    "gamma_proxy": 1_000_000.0,
                    "spread_pct": 0.5,
                    "pcr": 1.4,
                    "max_pain_distance": 150.0,
                    "volatility_regime": "HIGH",
                    "regime": "TREND",
                    "market_data": {"volume": 1000, "oi": 5000, "iv": 35.0},
                },
            }
        )

        response = client.get("/debug/scanner")
        assert response.status_code == 200
        payload = response.json()
        assert payload["symbols_loaded"] >= 1
        assert payload["scanner"]["symbols_scanned"] >= 1
        assert payload["scanner"]["passed_data_validation"] >= 1
        assert payload["scanner"]["passed_probability_engine"] >= 0
        assert "sample_rejections" in payload
        assert "sample_watchlist" in payload
        assert "sample_tradeable" in payload
    finally:
        if app is not None:
            pass
