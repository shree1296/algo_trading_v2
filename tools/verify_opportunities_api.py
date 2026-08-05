"""API-contract verification for the 7 Opportunities endpoints.

Builds a minimal FastAPI app that includes ONLY the opportunities router
(prefix /api/v1), seeds the OpportunitiesService singleton with simulated
runtime pipeline events, then asserts every documented endpoint:

  GET /api/v1/opportunities
  GET /api/v1/opportunities/summary
  GET /api/v1/opportunities/{id}
  GET /api/v1/opportunities/{id}/risk
  GET /api/v1/opportunities/{id}/technical
  GET /api/v1/opportunities/{id}/history
  GET /api/v1/opportunities/{id}/execution

returns the expected HTTP status, response schema, and ownership contract.
"""

from __future__ import annotations

from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend_v2.services.opportunities_service import opportunities_service
from backend_v2.api.opportunities_router import router as opportunities_router


def seed_pipeline() -> None:
    """Seed the singleton read-model via the same runtime event shapes the
    layer managers publish."""
    opportunities_service._handle_event(
        {
            "event_type": "SCANNER_CANDIDATE_EVENT",
            "candidate_id": "c1",
            "symbol": "NIFTY",
            "instrument": {"symbol": "NIFTY", "instrument_type": "OPTIDX"},
            "scanner": "MomentumScanner",
            "score": 82.0,
            "ltp": 24500,
            "trace_id": "t1",
            "metadata": {
                "strategy": "Momentum",
                "entry": 24500,
                "target": 24750,
                "stop_loss": 24350,
                "regime": "Trending",
                "pattern": "Breakout",
            },
        }
    )
    opportunities_service._handle_event(
        {
            "event_type": "PROBABILITY_UPDATED_EVENT",
            "candidate_id": "c1",
            "symbol": "NIFTY",
            "probability": 78.0,
            "confidence": 86.0,
            "brain_score": 88.0,
            "scanner_score": 82.0,
            "trace_id": "t1",
        }
    )
    opportunities_service._handle_event(
        {
            "event_type": "SIGNAL_GENERATED_EVENT",
            "candidate_id": "c1",
            "symbol": "NIFTY",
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
    opportunities_service._handle_event(
        {
            "event_type": "RISK_APPROVED_EVENT",
            "candidate_id": "c1",
            "symbol": "NIFTY",
            "approved": True,
            "liquidity_checks": {"liquidity_score": 85.0},
            "max_risk": 2500,
            "max_reward": 6250,
            "rr_ratio": 2.5,
            "trace_id": "t1",
            "metadata": {"kelly_percent": 12.5, "suggested_capital": 45000},
        }
    )
    opportunities_service._handle_event(
        {
            "event_type": "EXECUTION_CREATED_EVENT",
            "candidate_id": "c1",
            "symbol": "NIFTY",
            "order_id": "OID-1",
            "execution_status": "Ready",
            "broker_ready": True,
            "margin_available": True,
            "quantity": 75,
            "order_type": "LIMIT",
            "trace_id": "t1",
        }
    )


def main() -> None:
    opportunities_service.start()
    seed_pipeline()

    app = FastAPI(title="Opportunities API Test")
    app.include_router(opportunities_router, prefix="/api/v1")
    client = TestClient(app)

    # 1. List
    resp = client.get("/api/v1/opportunities")
    assert resp.status_code == 200, resp.status_code
    body = resp.json()
    assert isinstance(body, list) and len(body) == 1, body
    row = body[0]
    for field in (
        "rank", "id", "symbol", "instrument", "direction", "strategy",
        "probability", "confidence", "expectedValue", "brainScore", "risk",
        "liquidity", "rewardRisk", "action", "expiry", "currentPrice",
        "entry", "stopLoss", "target1", "target2", "target3",
    ):
        assert field in row, f"list row missing {field}"
    assert row["entry"] == 24500.0
    assert row["expectedValue"] > 0.0
    assert row["rank"] == 1
    print("GET /opportunities        -> 200 OK (bare array, ranked, deep-merge preserved)")

    # 2. Summary
    resp = client.get("/api/v1/opportunities/summary")
    assert resp.status_code == 200
    summary = resp.json()
    for field in (
        "totalOpportunities", "tradable", "watchlist", "averageConfidence",
        "averageEV", "marketBias", "activeStrategies",
    ):
        assert field in summary, f"summary missing {field}"
    assert summary["totalOpportunities"] == 1
    assert summary["tradable"] == 1
    assert summary["averageConfidence"] == 86.0
    assert summary["activeStrategies"] == ["Momentum"]
    print("GET /opportunities/summary -> 200 OK (7 KPI fields)")

    # 3. Detail
    resp = client.get("/api/v1/opportunities/c1")
    assert resp.status_code == 200
    detail = resp.json()
    for field in (
        "id", "summary", "aiExplanation", "risk", "technical",
        "supportingSignals", "contradictingSignals", "history", "execution",
    ):
        assert field in detail, f"detail missing {field}"
    assert detail["summary"]["rank"] == 1
    assert detail["summary"]["expectedValue"] > 0.0
    assert detail["summary"]["recommendation"] == "BUY"
    assert detail["aiExplanation"]["marketRegime"] == "Trending"
    assert detail["risk"]["entry"] == 24500.0
    assert detail["execution"]["brokerReady"] is True
    print("GET /opportunities/{id}    -> 200 OK (full drawer contract)")

    # 4-7. Sub-endpoints
    risk = client.get("/api/v1/opportunities/c1/risk")
    assert risk.status_code == 200
    assert risk.json()["rewardRisk"] == 2.5
    assert risk.json()["kellyPercent"] == 12.5
    print("GET /opportunities/{id}/risk      -> 200 OK")

    tech = client.get("/api/v1/opportunities/c1/technical")
    assert tech.status_code == 200
    for field in ("currentTrend", "vwap", "emaAlignment", "rsi", "atr", "ivRank", "pcr", "maxPain", "oiConcentration"):
        assert field in tech.json(), f"technical missing {field}"
    print("GET /opportunities/{id}/technical -> 200 OK")

    hist = client.get("/api/v1/opportunities/c1/history")
    assert hist.status_code == 200
    for field in ("pastSimilarSetups", "winRate", "averageWin", "averageLoss", "maxDrawdown", "profitFactor", "sharpe", "numberOfTrades"):
        assert field in hist.json(), f"history missing {field}"
    print("GET /opportunities/{id}/history   -> 200 OK")

    exec_resp = client.get("/api/v1/opportunities/c1/execution")
    assert exec_resp.status_code == 200
    for field in ("brokerReady", "riskApproved", "marginAvailable", "orderType", "positionSize", "executionStatus"):
        assert field in exec_resp.json(), f"execution missing {field}"
    print("GET /opportunities/{id}/execution -> 200 OK")

    # 404 null-safety
    missing = client.get("/api/v1/opportunities/nope")
    assert missing.status_code == 404
    missing_risk = client.get("/api/v1/opportunities/nope/risk")
    assert missing_risk.status_code == 404
    print("404 null-safety               -> 200 OK (404 for unknown id)")

    opportunities_service.stop()
    print("ALL OPPORTUNITIES API CONTRACT CHECKS PASSED")


if __name__ == "__main__":
    main()

