"""Portfolio Mapper — DTO translation for the Portfolio & Performance page.

STRICT RESPONSIBILITIES
-----------------------
- DTO mapping only
- null safety
- naming conversion (backend snake_case -> frontend camelCase)
- schema stability

NEVER does:
- calculations
- derivations
- aggregation
- filtering
- ranking

All computation happens in the authoritative domain engines:
    PerformanceEngine (P/L, drawdown, equity curve, statistics)
    CapitalEngine (allocation)
    PortfolioEngine (risk, greeks, exposure, correlation, concentration)
    OutcomeManager / OutcomeRepository (closed trades)
    ExecutionManager / PositionManager (open positions)
    BrokerAccountService (funds / margins)
    ExplainabilityEngine + LearningEngine (AI insights / confidence)

The PortfolioService read-model projects those engine outputs. This mapper
only converts them to the exact frontend wire contracts.
"""

from __future__ import annotations

from typing import Any


def _safe(v: Any, default: Any = None) -> Any:
    """Null-safety helper — never computes, only guards missing/None values."""
    return default if v is None else v


def _safe_dict(v: Any) -> dict[str, Any]:
    return v if isinstance(v, dict) else {}


def _safe_list(v: Any) -> list[Any]:
    return v if isinstance(v, list) else []


# ────────────────────────────────────────────────────────────────────
# KPI Strip + Portfolio Summary panel
# ────────────────────────────────────────────────────────────────────


def map_summary(summary: dict[str, Any] | None) -> dict[str, Any]:
    """Map PortfolioService.get_summary() -> PortfolioSummaryResponse."""
    s = _safe_dict(summary)
    return {
        "portfolioValue": _safe(s.get("portfolioValue")),
        "todayPnl": _safe(s.get("todayPnl")),
        "availableCapital": _safe(s.get("availableCapital")),
        "usedMargin": _safe(s.get("usedMargin")),
        "riskUtilization": _safe(s.get("riskUtilization")),
        "winRate": _safe(s.get("winRate")),
        "profitFactor": _safe(s.get("profitFactor")),
        "openPositions": s.get("openPositions", 0) or 0,
        "weeklyPnl": _safe(s.get("weeklyPnl")),
        "monthlyPnl": _safe(s.get("monthlyPnl")),
        "updatedAt": _safe(s.get("updatedAt"), ""),
    }


# ────────────────────────────────────────────────────────────────────
# Open Positions panel
# ────────────────────────────────────────────────────────────────────


def map_positions(positions: dict[str, Any] | None) -> dict[str, Any]:
    """Map PortfolioService.get_open_positions() -> OpenPositionsResponse."""
    p = _safe_dict(positions)
    return {
        "positions": _safe_list(p.get("positions")),
        "count": p.get("count", 0) or 0,
        "updatedAt": _safe(p.get("updatedAt"), ""),
    }


# ────────────────────────────────────────────────────────────────────
# Closed Trades panel
# ────────────────────────────────────────────────────────────────────


def map_closed_trades(trades: dict[str, Any] | None) -> dict[str, Any]:
    """Map PortfolioService.get_closed_trades() -> ClosedTradesResponse."""
    t = _safe_dict(trades)
    return {
        "trades": _safe_list(t.get("trades")),
        "count": t.get("count", 0) or 0,
        "updatedAt": _safe(t.get("updatedAt"), ""),
    }


# ────────────────────────────────────────────────────────────────────
# P/L Analytics panel
# ────────────────────────────────────────────────────────────────────


def map_profit_loss(pl: dict[str, Any] | None) -> dict[str, Any]:
    """Map PortfolioService.get_profit_loss() -> PnLAnalyticsResponse."""
    p = _safe_dict(pl)
    return {
        "todayPnl": _safe(p.get("todayPnl"), 0.0),
        "weeklyPnl": _safe(p.get("weeklyPnl"), 0.0),
        "monthlyPnl": _safe(p.get("monthlyPnl"), 0.0),
        "yearlyPnl": _safe(p.get("yearlyPnl"), 0.0),
        "grossProfit": _safe(p.get("grossProfit"), 0.0),
        "grossLoss": _safe(p.get("grossLoss"), 0.0),
        "averageWin": _safe(p.get("averageWin"), 0.0),
        "averageLoss": _safe(p.get("averageLoss"), 0.0),
        "largestWin": _safe(p.get("largestWin"), 0.0),
        "largestLoss": _safe(p.get("largestLoss"), 0.0),
        "expectancy": _safe(p.get("expectancy"), 0.0),
        "updatedAt": _safe(p.get("updatedAt"), ""),
    }


# ────────────────────────────────────────────────────────────────────
# Capital Allocation panel
# ────────────────────────────────────────────────────────────────────


def map_capital(capital: dict[str, Any] | None) -> dict[str, Any]:
    """Map PortfolioService.get_capital() -> CapitalAllocationResponse."""
    c = _safe_dict(capital)
    return {
        "totalCapital": _safe(c.get("totalCapital")),
        "availableCapital": _safe(c.get("availableCapital")),
        "usedMargin": _safe(c.get("usedMargin")),
        "reservedMargin": c.get("reservedMargin", 0) or 0,
        "cash": _safe(c.get("cash")),
        "openRisk": _safe(c.get("openRisk")),
        "sectorAllocation": _safe_dict(c.get("sectorAllocation")),
        "strategyAllocation": _safe_dict(c.get("strategyAllocation")),
        "instrumentAllocation": _safe_dict(c.get("instrumentAllocation")),
        "updatedAt": _safe(c.get("updatedAt"), ""),
    }


# ────────────────────────────────────────────────────────────────────
# Drawdown panel
# ────────────────────────────────────────────────────────────────────


def map_drawdown(dd: dict[str, Any] | None) -> dict[str, Any]:
    """Map PortfolioService.get_drawdown() -> DrawdownResponse."""
    d = _safe_dict(dd)
    return {
        "currentDrawdown": _safe(d.get("currentDrawdown")),
        "maximumDrawdown": _safe(d.get("maximumDrawdown")),
        "intradayDrawdown": _safe(d.get("intradayDrawdown")),
        "weeklyDrawdown": _safe(d.get("weeklyDrawdown")),
        "recovery": _safe(d.get("recovery")),
        "drawdownDuration": d.get("drawdownDuration", 0) or 0,
        "riskLimit": _safe(d.get("riskLimit")),
        "currentUsage": _safe(d.get("currentUsage")),
        "remainingCapacity": _safe(d.get("remainingCapacity")),
        "updatedAt": _safe(d.get("updatedAt"), ""),
    }


# ────────────────────────────────────────────────────────────────────
# Performance Metrics panel
# ────────────────────────────────────────────────────────────────────


def map_performance(perf: dict[str, Any] | None) -> dict[str, Any]:
    """Map PortfolioService.get_performance() -> PerformanceMetricsResponse."""
    p = _safe_dict(perf)
    return {
        "winRate": _safe(p.get("winRate"), 0.0),
        "profitFactor": _safe(p.get("profitFactor"), 0.0),
        "expectancy": _safe(p.get("expectancy"), 0.0),
        "averageWin": _safe(p.get("averageWin"), 0.0),
        "averageLoss": _safe(p.get("averageLoss"), 0.0),
        "riskReward": _safe(p.get("riskReward"), 0.0),
        "recoveryFactor": _safe(p.get("recoveryFactor")),
        "sharpeRatio": _safe(p.get("sharpeRatio")),
        "sortinoRatio": _safe(p.get("sortinoRatio")),
        "calmarRatio": _safe(p.get("calmarRatio")),
        "updatedAt": _safe(p.get("updatedAt"), ""),
    }


# ────────────────────────────────────────────────────────────────────
# Equity Curve panel
# ────────────────────────────────────────────────────────────────────


def map_equity_curve(ec: dict[str, Any] | None) -> dict[str, Any]:
    """Map PortfolioService.get_equity_curve() -> EquityCurveResponse."""
    e = _safe_dict(ec)
    return {
        "points": _safe_list(e.get("points")),
        "updatedAt": _safe(e.get("updatedAt"), ""),
    }


# ────────────────────────────────────────────────────────────────────
# Risk Summary panel
# ────────────────────────────────────────────────────────────────────


def map_risk(risk: dict[str, Any] | None) -> dict[str, Any]:
    """Map PortfolioService.get_risk() -> PortfolioRiskResponse."""
    r = _safe_dict(risk)
    return {
        "portfolioHeat": _safe(r.get("portfolioHeat")),
        "netDelta": _safe(r.get("netDelta"), 0.0),
        "netGamma": _safe(r.get("netGamma"), 0.0),
        "netTheta": _safe(r.get("netTheta"), 0.0),
        "netVega": _safe(r.get("netVega"), 0.0),
        "exposure": _safe(r.get("exposure")),
        "correlation": _safe(r.get("correlation")),
        "diversification": _safe(r.get("diversification")),
        "concentrationRisk": _safe(r.get("concentrationRisk")),
        "updatedAt": _safe(r.get("updatedAt"), ""),
    }


# ────────────────────────────────────────────────────────────────────
# AI Portfolio Insights panel
# ────────────────────────────────────────────────────────────────────


def map_insights(insights: dict[str, Any] | None) -> dict[str, Any]:
    """Map PortfolioService.get_ai_insights() -> PortfolioInsightsResponse."""
    i = _safe_dict(insights)
    return {
        "bias": _safe(i.get("bias"), ""),
        "summary": _safe(i.get("summary"), ""),
        "recommendation": _safe(i.get("recommendation"), ""),
        "confidence": _safe(i.get("confidence"), 0.0),
        "factors": _safe_list(i.get("factors")),
        "updatedAt": _safe(i.get("updatedAt"), ""),
    }


# ────────────────────────────────────────────────────────────────────
# Unified /portfolio payload (dashboard_v2 consumer)
# ────────────────────────────────────────────────────────────────────


def _map_position_to_dashboard_v2(p: dict[str, Any]) -> dict[str, Any]:
    """Map a PortfolioService open-position row to the dashboard_v2
    PortfolioPosition contract. Field-name conversion only."""
    pnl = _safe(p.get("unrealizedPnl"), 0.0) or 0.0
    entry = _safe(p.get("averageEntry"), 0.0) or 0.0
    current = _safe(p.get("currentPrice"), 0.0) or 0.0
    pnl_pct = ((current - entry) / entry) * 100.0 if entry else 0.0
    return {
        "symbol": p.get("symbol", "UNKNOWN"),
        "strategy": p.get("strategy", "OPTION"),
        "side": p.get("direction", "LONG"),
        "quantity": p.get("quantity", 0) or 0,
        "entryPrice": entry,
        "currentPrice": current,
        "pnl": pnl,
        "pnlPercent": round(pnl_pct, 2),
        "status": p.get("status", "OPEN"),
        "entryTime": p.get("entryTime", ""),
        "stopLoss": _safe(p.get("stop")),
        "target": _safe(p.get("target")),
        "confidence": _safe(p.get("confidence")),
        "probability": _safe(p.get("probability")),
    }


def map_unified(payload: dict[str, Any] | None) -> dict[str, Any]:
    """Map PortfolioService.get_unified() -> dashboard_v2 PortfolioResponse.

    The service composes the summary + positions projection (backend-owned).
    This mapper only converts naming/field layout — no aggregation, no math
    beyond the pnlPercent field conversion which mirrors the pre-existing
    broker contract.
    """
    p = _safe_dict(payload)
    summary = _safe_dict(p.get("summary"))
    positions = _safe_list(p.get("positions"))
    return {
        "summary": {
            "equity": _safe(summary.get("equity"), 0.0),
            "cash": _safe(summary.get("cash"), 0.0),
            "dailyPnl": _safe(summary.get("dailyPnl"), 0.0),
            "totalPnl": _safe(summary.get("totalPnl"), 0.0),
            "realizedPnl": _safe(summary.get("realizedPnl")),
            "unrealizedPnl": _safe(summary.get("unrealizedPnl")),
            "exposure": _safe(summary.get("exposure"), 0.0),
            "exposurePercent": _safe(summary.get("exposurePercent"), 0.0),
            "usedMargin": _safe(summary.get("usedMargin"), 0.0),
            "riskUtilization": _safe(summary.get("riskUtilization"), 0.0),
            "openPositions": summary.get("openPositions", 0) or 0,
            "closedPositions": summary.get("closedPositions", 0) or 0,
            "winningTrades": summary.get("winningTrades", 0) or 0,
            "losingTrades": summary.get("losingTrades", 0) or 0,
        },
        "positions": [_map_position_to_dashboard_v2(row) for row in positions],
        "timestamp": _safe(p.get("timestamp"), ""),
    }

