from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend_v2.api.routes import runtime_debug as runtime_debug_module


class FakeOpportunitiesService:
    def get_runtime(self):
        return {
            "events_seen": 3,
            "opportunities_cached": 2,
            "initialized": True,
            "market_session": "OPEN",
            "last_reset_event": "MARKET_OPEN",
            "last_updated_at": "2026-08-02T10:00:00Z",
            "pipeline_states": {"PROBABILITY_UPDATED_EVENT": 1, "SIGNAL_GENERATED_EVENT": 1},
            "trace_ids": ["trace-1", "trace-2"],
            "recent_opportunities": [
                {"id": "NIFTY-1", "last_event": "PROBABILITY_UPDATED_EVENT", "last_stage": "PROBABILITY", "updated_at": "2026-08-02T10:00:00Z"}
            ],
        }


def test_opportunities_runtime_debug_endpoint_returns_runtime_snapshot(monkeypatch):
    app = FastAPI()
    app.include_router(runtime_debug_module.router)
    client = TestClient(app)

    monkeypatch.setattr(runtime_debug_module, "opportunities_service", FakeOpportunitiesService())

    response = client.get("/debug/opportunities-runtime")

    assert response.status_code == 200
    body = response.json()
    assert body["service"]["market_session"] == "OPEN"
    assert body["service"]["events_seen"] == 3
    assert body["pipeline_states"]["PROBABILITY_UPDATED_EVENT"] == 1
    assert body["recent_opportunities"][0]["id"] == "NIFTY-1"
