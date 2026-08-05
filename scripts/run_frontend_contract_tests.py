import os
import sys
from fastapi.testclient import TestClient
import traceback

# Ensure project root is on PYTHONPATH so `from backend_v2 ...` works
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

# Ensure tmp directory exists for redirected outputs
TMP_DIR = os.path.join(ROOT, "tmp")
os.makedirs(TMP_DIR, exist_ok=True)

from backend_v2.core.application import create_app
from backend_v2.layer1_market.market_state import update_live_quote


def run_tests():
    app = create_app()
    results = []
    try:
        with TestClient(app) as client:
            # Market dashboard checks
            try:
                update_live_quote("NIFTY", {"ltp": 25100.0, "volume": 1200, "oi": 5000, "change_oi": 100, "timestamp": 1710000000, "event_timestamp": 1710000000, "received_timestamp": 1710000000})
                update_live_quote("BANKNIFTY", {"ltp": 51800.0, "volume": 900, "oi": 3200, "change_oi": 80, "timestamp": 1710000000, "event_timestamp": 1710000000, "received_timestamp": 1710000000})

                r = client.get("/api/v1/market/dashboard")
                assert r.status_code == 200
                payload = r.json()
                assert payload["nifty"]["symbol"] == "NIFTY"
                assert payload["banknifty"]["symbol"] == "BANKNIFTY"
                results.append(("market_dashboard_and_expiries_contract", True, ""))
            except Exception as e:
                results.append(("market_dashboard_and_expiries_contract", False, traceback.format_exc()))

            # Debug endpoints
            try:
                r = client.get("/debug/stats")
                assert r.status_code == 200
                assert r.json()["available_capital"] >= 0

                r = client.get("/debug/live-quotes")
                assert r.status_code == 200
                assert isinstance(r.json().get("sample"), list)

                r = client.get("/debug/orders")
                assert r.status_code == 200

                r = client.get("/debug/ai-learning-page")
                assert r.status_code == 200
                assert r.json()["status"] == "success"
                results.append(("debug_endpoints_contract", True, ""))
            except Exception:
                results.append(("debug_endpoints_contract", False, traceback.format_exc()))

            # Websocket route
            try:
                with client.websocket_connect("/api/v1/ws/market") as ws:
                    first = ws.receive_json()
                    assert first["event_type"] == "connection_established"
                results.append(("legacy_websocket_routes_are_available", True, ""))
            except Exception:
                results.append(("legacy_websocket_routes_are_available", False, traceback.format_exc()))

    except Exception:
        results.append(("test_setup", False, traceback.format_exc()))

    for name, ok, info in results:
        status = "PASS" if ok else "FAIL"
        print(f"{name}: {status}")
        if not ok:
            print(info)


if __name__ == "__main__":
    run_tests()
