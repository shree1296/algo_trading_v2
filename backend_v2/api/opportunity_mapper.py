"""API mappers for the Opportunities endpoints.

Pure functions only.
No business logic.
No calculations.
No ranking.

These mappers translate the read-model projections produced by
OpportunitiesService into stable frontend contract shapes.
"""

from __future__ import annotations

from typing import Any


def map_opportunity(row: dict[str, Any]) -> dict[str, Any]:
    """Map a single ranked opportunity row to the frontend table contract."""
    return {
        "rank": row.get("rank", 0),
        "id": row.get("id"),
        "symbol": row.get("symbol"),
        "instrument": row.get("instrument"),
        "direction": row.get("direction"),
        "strategy": row.get("strategy"),
        "probability": row.get("probability", 0.0),
        "confidence": row.get("confidence", 0.0),
        # expectedValue — the allocator sets both expected_value and
        # expectedValue ONCE. The fallback to expected_value keeps the mapper
        # null-safe for any pre-existing cached rows without re-computing EV.
        "expectedValue": row.get("expectedValue", row.get("expected_value", 0.0)),
        "brainScore": row.get("brainScore", 0.0),
        "risk": row.get("risk", "MEDIUM"),
        "liquidity": row.get("liquidity", 0.0),
        "rewardRisk": row.get("rewardRisk", 0.0),
        "action": row.get("action", "WATCH"),
        "expiry": row.get("expiry", ""),
        "currentPrice": row.get("currentPrice", 0.0),
        "entry": row.get("entry", 0.0),
        "stopLoss": row.get("stopLoss", 0.0),
        "target1": row.get("target1", 0.0),
        "target2": row.get("target2", 0.0),
        "target3": row.get("target3", 0.0),
        "badge": row.get("badge"),
        "lastEvaluated": row.get("lastEvaluated"),
        "pinned": bool(row.get("pinned", False)),
    }


def map_opportunity_list(rows: list[dict[str, Any]] | None) -> list[dict[str, Any]]:
    return [map_opportunity(row) for row in (rows or [])]


def map_summary(summary: dict[str, Any] | None) -> dict[str, Any]:
    if not isinstance(summary, dict):
        summary = {}
    return {
        "totalOpportunities": summary.get("totalOpportunities", 0),
        "tradable": summary.get("tradable", 0),
        "watchlist": summary.get("watchlist", 0),
        "averageConfidence": summary.get("averageConfidence", 0.0),
        "averageEV": summary.get("averageEV", 0.0),
        "marketBias": summary.get("marketBias", "Neutral"),
        "activeStrategies": summary.get("activeStrategies", []),
    }


def map_detail(detail: dict[str, Any] | None) -> dict[str, Any] | None:
    """Map the full detail projection (drawer contract)."""
    if detail is None:
        return None
    return detail

