from __future__ import annotations

from types import SimpleNamespace

from backend_v2.services.option_analytics_projection_service import OptionAnalyticsProjectionService


class _FakeAnalyticsService:
    def __init__(self, snapshot: dict) -> None:
        self.option_chain_cache = {"NIFTY": snapshot}


class _FakeOptionChainManager:
    def __init__(self, snapshot: dict) -> None:
        self.analytics_service = _FakeAnalyticsService(snapshot)


def test_projection_service_builds_summary_and_chain_payloads() -> None:
    snapshot = {
        "spot": 22000,
        "atm": 22000,
        "expiry": "2026-08-27",
        "pcr": 1.35,
        "max_pain": 21800,
        "pcr_sentiment": "Bullish",
        "flow_bias": 0.2,
        "chain": [
            {
                "strike": 21800,
                "ce_iv": 0.18,
                "pe_iv": 0.22,
                "ce_oi": 100,
                "ce_change_oi": 10,
                "ce_volume": 20,
                "pe_oi": 90,
                "pe_change_oi": 5,
                "pe_volume": 15,
                "ce_ltp": 120,
                "ce_bid": 118,
                "ce_ask": 122,
                "pe_ltp": 80,
                "pe_bid": 78,
                "pe_ask": 82,
                "ce_greeks": {"delta": 0.4, "gamma": 0.01, "theta": -0.2, "vega": 0.3, "rho": 0.1},
                "pe_greeks": {"delta": -0.3, "gamma": 0.02, "theta": -0.1, "vega": 0.25, "rho": 0.08},
            }
        ],
    }

    service = OptionAnalyticsProjectionService(_FakeOptionChainManager(snapshot))

    summary = service.get_summary("NIFTY")
    assert summary["instrument"] == "NIFTY"
    assert summary["expiry"] == "2026-08-27"
    assert summary["marketBias"] == "Bullish"
    assert summary["pcr"] == 1.35

    chain = service.get_chain("NIFTY")
    assert chain["chain"][0]["strike"] == 21800
    assert chain["chain"][0]["ce_iv"] == 18.0
    assert chain["chain"][0]["pe_iv"] == 22.0
    assert chain["chain"][0]["ce_delta"] == 0.4


def test_projection_service_uses_runtime_snapshots_for_intraday_and_insights() -> None:
    snapshot = {
        "spot": 22000,
        "atm": 22000,
        "expiry": "2026-08-27",
        "pcr": 1.35,
        "max_pain": 21800,
        "pcr_sentiment": "Bullish",
        "flow_bias": 0.2,
        "chain": [],
    }

    intraday_runtime = SimpleNamespace(
        get_latest_snapshot=lambda symbol: {
            "instrument": symbol,
            "expiry": "2026-08-27",
            "oiTimeline": [{"time": "09:30", "value": 1234}],
            "pcrTimeline": [{"time": "09:30", "value": 1.35}],
            "maxPainTimeline": [{"time": "09:30", "value": 21800}],
            "ivTimeline": [{"time": "09:30", "value": 18.2}],
            "volumeTimeline": [{"time": "09:30", "value": 4000}],
            "greeksTimeline": [{"time": "09:30", "delta": 0.4, "gamma": 0.01, "theta": -0.2, "vega": 0.3}],
            "updatedAt": "2026-08-03T00:00:00Z",
        }
    )
    insights_runtime = SimpleNamespace(
        get_latest_snapshot=lambda symbol: {
            "instrument": symbol,
            "expiry": "2026-08-27",
            "bias": "Bullish",
            "summary": "Momentum is improving.",
            "expectedMove": "200 pts",
            "confidence": 78,
            "factors": ["PCR is rising", "Volume is expanding"],
            "updatedAt": "2026-08-03T00:00:00Z",
        }
    )

    manager = _FakeOptionChainManager(snapshot)
    manager.intraday_runtime = intraday_runtime
    manager.insights_runtime = insights_runtime

    service = OptionAnalyticsProjectionService(manager)

    intraday = service.get_intraday("NIFTY")
    assert intraday["oiTimeline"][0]["value"] == 1234
    assert intraday["pcrTimeline"][0]["value"] == 1.35

    insights = service.get_insights("NIFTY")
    assert insights["bias"] == "Bullish"
    assert insights["expectedMove"] == "200 pts"
    assert insights["factors"][0] == "PCR is rising"
