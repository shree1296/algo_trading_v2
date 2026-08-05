from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend_v2.api.debug_metrics_router import router as debug_metrics_router


def test_debug_metrics_endpoint_returns_diagnostic_payload() -> None:
    app = FastAPI()
    app.include_router(debug_metrics_router)

    with TestClient(app) as client:
        response = client.get("/debug/metrics", params={"symbol": "NIFTY"})

    assert response.status_code == 200
    payload = response.json()
    assert payload["symbol"] == "NIFTY"
    assert "metrics" in payload
    assert "PCR" in payload["metrics"]
    assert "formula" in payload["metrics"]["PCR"]
    assert "validation" in payload["metrics"]["PCR"]
