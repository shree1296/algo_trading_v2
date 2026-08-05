from __future__ import annotations

from backend_v2.api.models import DashboardHeaderResponse
from backend_v2.services.dashboard_header_service import DashboardHeaderService


class DummyExecutionManager:
    def get_account_summary(self):
        return {"capital": 1000.0, "availableMargin": 500.0, "dailyPnL": 20.0}


def test_dashboard_header_serializes_numeric_timestamps(monkeypatch):
    service = DashboardHeaderService()

    monkeypatch.setattr(
        "backend_v2.services.dashboard_header_service.market_status_service.get_market_status",
        lambda: {
            "nifty": 100.0,
            "banknifty": 200.0,
            "vix": 15.0,
            "feed_status": "LIVE",
            "data_source": "live",
            "quote_timestamp": 1784916339.9777157,
            "market_open": True,
        },
    )
    monkeypatch.setattr(
        "backend_v2.services.dashboard_header_service.broker_status_service.get_status",
        lambda: "CONNECTED",
    )
    monkeypatch.setattr(
        "backend_v2.services.dashboard_header_service.get_latency_stats",
        lambda: {"samples": 0, "broker_latency_avg": 0.0, "broker_latency_max": 0.0, "processing_latency_avg": 0.0, "processing_latency_max": 0.0},
    )
    monkeypatch.setattr(
        "backend_v2.services.dashboard_header_service.compute_feed_age_ms",
        lambda *_args, **_kwargs: 0,
    )
    class BuilderStub:
        def add(self, *args, **kwargs):
            return self

        def build(self, *args, **kwargs):
            return {
                "capital": "ok",
                "dailyPnL": "ok",
                "availableMargin": "ok",
                "nifty": "ok",
                "bankNifty": "ok",
                "indiaVix": "ok",
                "latencyMs": "ok",
                "aiVersion": "ok",
                "data_source": "live",
                "feed_status": "LIVE",
            }

    monkeypatch.setattr(
        "backend_v2.services.dashboard_header_service.dashboard_status_builder",
        BuilderStub(),
    )

    payload = service.get_dashboard_header(DummyExecutionManager())
    response = DashboardHeaderResponse.model_validate(payload)

    assert response.quote_timestamp is not None
    assert response.pipeline.feed.timestamp is not None
    assert response.pipeline.feed.timestamp.endswith("Z") or "T" in response.pipeline.feed.timestamp
