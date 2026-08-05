"""End-to-end functional verification of the OpportunitiesService read-model.

Simulates the authoritative runtime pipeline events exactly as the layer
managers publish them (SCANNER -> PROBABILITY -> SIGNAL -> RISK), then verifies:

  - one opportunity record per candidate (no duplicates)
  - nested metadata preserved across partial events (deep merge)
  - EV + ranking owned by OpportunityAllocator (Layer 19)
  - summary aggregates
  - detail drawer sub-contracts (risk / technical / execution)
  - MARKET_CLOSE session reset clears the universe
"""

from __future__ import annotations

from backend_v2.services.opportunities_service import OpportunitiesService


def publish_scanner_event(svc: OpportunitiesService, cid: str, symbol: str) -> None:
    svc._handle_event(
        {
            "event_type": "SCANNER_CANDIDATE_EVENT",
            "candidate_id": cid,
            "symbol": symbol,
            "instrument": {"symbol": symbol, "instrument_type": "OPTIDX"},
            "scanner": "MomentumScanner",
            "score": 82.0,
            "ltp": 24500,
            "trace_id": "t1",
            "metadata": {
                "strategy": "Momentum",
                "entry": 24500,
                "target": 24750,
                "stop_loss": 24350,
            },
        }
    )


def publish_probability_event(svc: OpportunitiesService, cid: str, symbol: str) -> None:
    svc._handle_event(
        {
            "event_type": "PROBABILITY_UPDATED_EVENT",
            "candidate_id": cid,
            "symbol": symbol,
            "probability": 78.0,
            "confidence": 86.0,
            "brain_score": 88.0,
            "scanner_score": 82.0,
            "trace_id": "t1",
            "metadata": {"regime": "Trending", "pattern": "Breakout"},
        }
    )


def publish_signal_event(svc: OpportunitiesService, cid: str, symbol: str) -> None:
    svc._handle_event(
        {
            "event_type": "SIGNAL_GENERATED_EVENT",
            "candidate_id": cid,
            "symbol": symbol,
            "action": "BUY",
            "confidence": 86.0,
            "probability": 78.0,
            "brain_score": 88.0,
            "strategy": "Momentum",
            "pattern": "Breakout",
            "regime": "Trending",
            "trace_id": "t1",
        }
    )


def publish_risk_approved_event(svc: OpportunitiesService, cid: str, symbol: str) -> None:
    svc._handle_event(
        {
            "event_type": "RISK_APPROVED_EVENT",
            "candidate_id": cid,
            "symbol": symbol,
            "approved": True,
            "liquidity_checks": {"liquidity_score": 85.0},
            "max_risk": 2500,
            "max_reward": 6250,
            "rr_ratio": 2.5,
            "trace_id": "t1",
            "metadata": {"kelly_percent": 12.5, "suggested_capital": 45000},
        }
    )


def main() -> None:
    svc = OpportunitiesService()
    svc.start()

    # ── Simulate the full pipeline for one candidate ──
    publish_scanner_event(svc, "c1", "NIFTY")
    publish_probability_event(svc, "c1", "NIFTY")
    publish_signal_event(svc, "c1", "NIFTY")
    publish_risk_approved_event(svc, "c1", "NIFTY")

    rows = svc.get_opportunities()
    print("LIST:", [(r["rank"], r["id"], r["symbol"], r["instrument"], r["expectedValue"], r["confidence"], r["action"]) for r in rows])
    assert len(rows) == 1, f"Expected 1 opportunity, got {len(rows)}"
    assert rows[0]["entry"] == 24500.0, f"entry lost: {rows[0]['entry']}"
    assert rows[0]["stopLoss"] == 24350.0, f"stopLoss lost: {rows[0]['stopLoss']}"
    assert rows[0]["target1"] == 24750.0, f"target1 lost: {rows[0]['target1']}"
    assert rows[0]["expectedValue"] > 0.0, f"EV not computed: {rows[0]['expectedValue']}"
    assert rows[0]["instrument"] == "Index Options", f"instrument label: {rows[0]['instrument']}"
    print("DEEP-MERGE OK: entry/stopLoss/target1/EV preserved")

    summary = svc.get_summary()
    print("SUMMARY:", summary)
    assert summary["totalOpportunities"] == 1
    assert summary["tradable"] == 1
    assert summary["averageConfidence"] == 86.0
    assert summary["marketBias"] == "Bullish"
    assert summary["activeStrategies"] == ["Momentum"]
    print("SUMMARY OK")

    detail = svc.get_detail("c1")
    assert detail is not None
    print("DETAIL keys:", sorted(detail.keys()))
    assert detail["summary"]["rank"] == 1
    assert detail["summary"]["expectedValue"] > 0.0
    assert detail["aiExplanation"]["marketRegime"] == "Trending"
    assert detail["risk"]["rewardRisk"] == 2.5
    assert detail["risk"]["kellyPercent"] == 12.5
    assert detail["technical"]["currentTrend"] == "Neutral"
    assert detail["execution"]["riskApproved"] is True
    print("DETAIL OK")

    risk = svc.get_risk("c1")
    assert risk and risk["entry"] == 24500.0
    print("RISK OK:", risk)

    technical = svc.get_technical("c1")
    assert technical is not None
    print("TECH OK:", technical)

    execution = svc.get_execution("c1")
    assert execution is not None
    print("EXEC OK:", execution)

    runtime = svc.get_runtime()
    print("RUNTIME:", runtime)
    assert runtime["opportunities_cached"] == 1

    # ── MARKET_CLOSE session reset ──
    svc._handle_session_event({"event": "MARKET_CLOSE"})
    after_close = svc.get_runtime()
    print("AFTER_MARKET_CLOSE:", after_close)
    assert after_close["opportunities_cached"] == 0
    assert svc.get_opportunities() == []
    assert svc.get_summary()["totalOpportunities"] == 0
    print("SESSION RESET OK")

    svc.stop()
    print("ALL OPPORTUNITIES SERVICE CHECKS PASSED")


if __name__ == "__main__":
    main()

