"""Tests for the Portfolio & Performance page runtime debug endpoint.

Mirrors ``test_opportunities_runtime_debug.py``: the debug endpoint must
expose the PortfolioService read-model projection health without mutating
any production runtime state.
"""

from __future__ import annotations

from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend_v2.api.routes import runtime_debug as runtime_debug_module


class FakePortfolioService:
    def get_runtime(self):
        return {
            "events_seen": 5,
            "positions_cached": 3,
            "outcomes_cached": 2,
            "initialized": True,
            "market_session": "OPEN",
            "last_reset_event": "MARKET_OPEN",
            "last_updated_at": "2026-08-02T10:00:00Z",
            "pipeline_states": {
                "PORTFOLIO_SUMMARY_EVENT": 1,
                "POSITION_OPENED_EVENT": 2,
                "OUTCOME_RESOLVED_EVENT": 1,
                "ORDERT_FILLED_EVENT": 0,
            },
            "trace_ids": ["trace-1", "trace-2"],
        }


def test_portfolio_runtime_debug_endpoint_returns_runtime_snapshot(monkeypatch):
    app = FastAPI()
    app.include_router(runtime_debug_module.router)
    client = TestClient(app)

    monkeypatch.setattr(runtime_debug_module, "portfolio_service", FakePortfolioService())

    response = client.get("/debug/portfolio-runtime")

    assert response.status_code == 200
    body = response.json()
    assert body["service"]["market_session"] == "OPEN"
    assert body["service"]["events_seen"] == 5
    assert body["service"]["positions_cached"] == 3
    assert body["service"]["outcomes_cached"] == 2
    assert body["pipeline_states"]["POSITION_OPENED_EVENT"] == 2
    assert body["trace_ids"] == ["trace-1", "trace-2"]
    assert body["service"]["initialized"] is True


def test_portfolio_runtime_debug_endpoint_reports_uninitialized_fallback(monkeypatch):
    """Defensive fallback when get_runtime raises must still return 200."""

    class ExplodingService:
        def get_runtime(self):
            raise RuntimeError("boom")

    app = FastAPI()
    app.include_router(runtime_debug_module.router)
    client = TestClient(app)

    monkeypatch.setattr(runtime_debug_module, "portfolio_service", ExplodingService())

    response = client.get("/debug/portfolio-runtime")

    assert response.status_code == 200
    body = response.json()
    # Defensive fallback: endpoint still returns a stable snapshot shape
    assert body["service"]["initialized"] is False
    assert body["service"]["events_seen"] == 0
    assert body["service"]["positions_cached"] == 0
    assert body["service"]["outcomes_cached"] == 0

