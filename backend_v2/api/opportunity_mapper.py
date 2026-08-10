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
    """Map a single ranked opportunity row to the frontend table contract.

    Availability-first mapping:
      - Authoritative per-opportunity AI/trading intelligence (probability,
        confidence, brainScore, expectedValue, decisionState, decisionScore,
        capital allocation, rewardRisk, liquidity, quantity, reasons) is
        passed through VERBATIM when present and ``None`` when unavailable.
        The frontend renders ``null`` as "N/A" — never 0.
      - ``decisionState`` is the canonical decision state emitted by the
        DecisionTrace / EV Engine (ACCEPT/REJECT/WATCH/WAIT). It is never
        re-derived from legacy ``decision`` on the frontend.
      - ``decisionTrace`` is the immutable frozen DecisionTrace record
        (passed through from ``ev_detail.decision_trace``). It is never
        reconstructed on the frontend.
      - ``capital`` / ``capitalPercent`` / ``priority`` are Layer 19
        CapitalCompetition outputs. Only present when an authoritative
        allocation exists.
      - ``rank`` is the authoritative OpportunityAllocator (Layer 19)
        competition ranking. The frontend never re-sorts to produce it.
    """
    ev_detail = row.get("ev_detail")
    decision_trace = None
    if isinstance(ev_detail, dict):
        decision_trace = ev_detail.get("decision_trace")

    return {
        "rank": row.get("rank", 0),
        "id": row.get("id"),
        "symbol": row.get("symbol"),
        "instrument": row.get("instrument"),
        "direction": row.get("direction"),
        "strategy": row.get("strategy"),
        # Availability-safe: null (not 0.0) when the pipeline has not emitted
        # an authoritative value. Frontend renders "N/A".
        "probability": row.get("probability"),
        "confidence": row.get("confidence"),
        # expectedValue — the allocator sets both expected_value and
        # expectedValue ONCE. The fallback to expected_value keeps the mapper
        # null-safe for any pre-existing cached rows without re-computing EV.
        "expectedValue": row.get("expectedValue", row.get("expected_value")),
        "brainScore": row.get("brainScore"),
        "risk": row.get("risk", "MEDIUM"),
        "liquidity": row.get("liquidity"),
        "rewardRisk": row.get("rewardRisk"),
        "action": row.get("action", "WATCH"),
        "expiry": row.get("expiry", ""),
        "currentPrice": row.get("currentPrice"),
        "entry": row.get("entry"),
        "stopLoss": row.get("stopLoss"),
        "target1": row.get("target1"),
        "target2": row.get("target2"),
        "target3": row.get("target3"),
        "badge": row.get("badge"),
        "lastEvaluated": row.get("lastEvaluated"),
        "pinned": bool(row.get("pinned", False)),
        # ── Real-time AI decision surface (backend-owned, passed through) ──
        # Canonical decision state from DecisionTrace / EV Engine.
        "decisionState": row.get("decision_state"),
        "decisionScore": row.get("decision_score"),
        "evReasoning": row.get("ev_reasoning"),
        "decisionTrace": decision_trace,
        # Capital rejection / risk verdicts owned by RiskEngine.
        "rejectedFactors": row.get("rejected_factors"),
        # Availability (LIVE / STALE / MARKET_CLOSED / NOT_COMPUTED / ...).
        "availability": row.get("availability"),
        # CapitalCompetition (Layer 19) allocation outputs — only when present.
        "capital": row.get("capital"),
        "capitalPercent": row.get("capital_percent"),
        "priority": row.get("priority"),
        # Execution readiness (position size / quantity) — backend-owned.
        "quantity": row.get("quantity", row.get("positionSize")),
    }


def map_opportunity_list(rows: list[dict[str, Any]] | None) -> list[dict[str, Any]]:
    return [map_opportunity(row) for row in (rows or [])]


def map_summary(summary: dict[str, Any] | None) -> dict[str, Any]:
    if not isinstance(summary, dict):
        summary = {}

    # expectedValue / decisionEngine blocks are additive, backend-owned
    # projections. They are passed through verbatim (null-safe defaults for
    # callers that still emit the legacy summary shape). The frontend NEVER
    # computes these — it renders backend-sourced values, with null -> "N/A".
    expected_value = summary.get("expectedValue")
    if not isinstance(expected_value, dict):
        expected_value = {
            "average": None,
            "portfolio": None,
            "changePct": None,
            "status": "WAITING_FOR_LIVE_DATA",
        }

    decision_engine = summary.get("decisionEngine")
    if not isinstance(decision_engine, dict):
        decision_engine = {
            "accepted": None,
            "watching": None,
            "waiting": None,
            "rejected": None,
            "status": "OFFLINE",
        }

    # ── statistics.decisionTrace (DecisionTrace Engine — backend-owned) ──
    # Preserved verbatim so the Dashboard's Decision Trace (Section 3A) renders
    # exactly what the backend tracked/covers. Never reconstructed frontend-side.
    statistics = summary.get("statistics")
    if not isinstance(statistics, dict):
        statistics = None

    # ── topReasoning (DecisionTrace / EV Engine — backend-owned final order) ─
    # Passed through verbatim (max 5, backend order). The frontend only maps
    # polarity to a display icon. When absent, it is [] -> the frontend shows
    # "N/A" for no reasoning.
    top_reasoning = summary.get("topReasoning")
    if not isinstance(top_reasoning, list):
        top_reasoning = []

    return {
        "totalOpportunities": summary.get("totalOpportunities", 0),
        "tradable": summary.get("tradable", 0),
        "watchlist": summary.get("watchlist", 0),
        "averageConfidence": summary.get("averageConfidence", 0.0),
        "averageEV": summary.get("averageEV", 0.0),
        "expectedValue": expected_value,
        "decisionEngine": decision_engine,
        "marketBias": summary.get("marketBias", "Neutral"),
        "activeStrategies": summary.get("activeStrategies", []),
        "statistics": statistics,
        "topReasoning": top_reasoning,
    }


def map_detail(detail: dict[str, Any] | None) -> dict[str, Any] | None:
    """Map the full detail projection (drawer contract)."""
    if detail is None:
        return None
    return detail

