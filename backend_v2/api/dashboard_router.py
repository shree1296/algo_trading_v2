from __future__ import annotations

import logging
import time
from datetime import datetime, timezone
from typing import Any

from fastapi import APIRouter, Depends

from backend_v2.api.dashboard_utils import fmt_clock
from backend_v2.api.models import DashboardHeaderResponse, AnalyticsResponse
from backend_v2.core.dependencies import get_broker_auth_service, get_live_quotes, get_execution_manager, get_analytics_service
from backend_v2.layer1_market.market_status_service import market_status_service
from backend_v2.services.dashboard_header_service import dashboard_header_service

logger = logging.getLogger(__name__)

router = APIRouter()


@router.get("/dashboard/header", response_model=DashboardHeaderResponse)
async def dashboard_header(
    broker_service: Any = Depends(get_broker_auth_service),
    live_quotes: Any = Depends(get_live_quotes),
    execution_manager: Any = Depends(get_execution_manager),
) -> dict[str, Any]:
    """Dashboard header summary used by dashboard_v2/Header.

    Returns market status, index quotes, broker account summary,
    data freshness indicators, and pipeline latency breakdown.
    """
    return dashboard_header_service.get_dashboard_header(execution_manager)


@router.get("/dashboard/market")
async def dashboard_market(
    analytics_service: Any = Depends(get_analytics_service),
) -> dict[str, Any]:
    """Market overview dashboard — index quotes, feed status, and analytics summary.

    Uses MarketStatusService (hybrid: LIVE_QUOTES → REST → Snapshot) for all
    market data — the router does NOT access LIVE_QUOTES directly.
    Consumes analytics through AnalyticsService.get_dashboard_summary()
    instead of reading OptionChainManager directly.

    Returns a lightweight payload suitable for dashboard market cards:
      - market: status, feed_status, data_source
      - indices: nifty, bankNifty, sensex, finnifty, midcpnifty, bankex (ltp only)
      - analytics: per-symbol pcr, sentiment, regime, max_pain, atm, spot, expiry
      - timestamp, latencyMs
    """
    start_time = time.perf_counter()
    now = datetime.now(timezone.utc)

    # ── Market status via hybrid service (no direct LIVE_QUOTES access) ──
    status = market_status_service.get_market_status()

    market_status = "LIVE" if status.get("market_open") else "CLOSED"

    # ── Analytics summary via AnalyticsService (not OptionChainManager) ──
    nifty_analytics = analytics_service.get_dashboard_summary("NIFTY")
    banknifty_analytics = analytics_service.get_dashboard_summary("BANKNIFTY")
    # (Optionally add analytics for other indices if the service supports them)

    latency_ms = int((time.perf_counter() - start_time) * 1000)

    return {
        "market": {
            "status": market_status,
            "feed_status": status.get("feed_status", "OFFLINE"),
            "data_source": status.get("data_source", "none"),
        },
        "indices": {
            "nifty": {
                "ltp": status.get("nifty"),
                "change": None,
                "changePercent": None,
            },
            "bankNifty": {
                "ltp": status.get("banknifty"),
                "change": None,
                "changePercent": None,
            },
            "sensex": {
                "ltp": status.get("sensex"),
                "change": None,
                "changePercent": None,
            },
            "finnifty": {
                "ltp": status.get("finnifty"),
                "change": None,
                "changePercent": None,
            },
            "midcpnifty": {
                "ltp": status.get("midcpnifty"),
                "change": None,
                "changePercent": None,
            },
            "bankex": {
                "ltp": status.get("bankex"),
                "change": None,
                "changePercent": None,
            },
        },
        "analytics": {
            "nifty": nifty_analytics,
            "banknifty": banknifty_analytics,
        },
        "timestamp": fmt_clock(now),
        "latencyMs": latency_ms,
    }


@router.get(
    "/dashboard/analytics",
    response_model=AnalyticsResponse,
)
async def dashboard_analytics(
    analytics_service: Any = Depends(get_analytics_service),
    execution_manager: Any = Depends(get_execution_manager),
):
    """Return aggregated analytics data for the dashboard.

    This endpoint provides a structured summary of key analytics metrics
    used by the dashboard's analytics widgets.

    Trading-performance values are now owned by the portfolio/execution
    backend, not the option-chain analytics layer. The route enriches the
    Layer 3 payload with execution-derived performance metrics when the
    execution manager can supply them.
    """
    payload = analytics_service.get_dashboard_analytics() or {}

    positions: list[dict[str, Any]] = []
    summary: dict[str, Any] = {}
    try:
        if hasattr(execution_manager, "get_positions"):
            positions = execution_manager.get_positions() or []
    except Exception:
        positions = []
    try:
        if hasattr(execution_manager, "get_account_summary"):
            summary = execution_manager.get_account_summary() or {}
    except Exception:
        summary = {}

    pnls = [float(p.get("pnl", 0) or 0) for p in positions if isinstance(p, dict)]
    wins = [p for p in pnls if p > 0]
    losses = [abs(p) for p in pnls if p < 0]
    total_trades = len(wins) + len(losses)

    avg_win = round(sum(wins) / len(wins), 2) if wins else None
    avg_loss = round(sum(losses) / len(losses), 2) if losses else None
    risk_reward = round(avg_win / avg_loss, 2) if avg_win is not None and avg_loss not in (None, 0) else None
    net_pnl = summary.get("totalPnl")
    if net_pnl is None:
        net_pnl = round(sum(pnls), 2) if pnls else None
    win_rate = round((len(wins) / total_trades * 100.0), 1) if total_trades else None

    # ── WS5 — Winning Edge: backend-owned expectancy & edge ──
    # expectancy = (win_rate × avg_win) − (loss_rate × avg_loss)
    expectancy = None
    edge = None
    if win_rate is not None and avg_win is not None and avg_loss is not None and total_trades > 0:
        loss_rate = 100.0 - win_rate
        expectancy = round(
            (win_rate / 100.0) * avg_win - (loss_rate / 100.0) * avg_loss,
            2,
        )
        if avg_loss != 0:
            edge = round(expectancy / avg_loss, 2)

    payload["netPnL"] = net_pnl
    payload["winRate"] = win_rate
    payload["avgWin"] = avg_win
    payload["avgLoss"] = avg_loss
    payload["riskReward"] = risk_reward
    payload["winningTrades"] = len(wins)
    payload["expectancy"] = expectancy
    payload["edge"] = edge

    availability = dict(payload.get("availability") or {})
    availability.setdefault("riskReward", {
        "status": "available" if risk_reward is not None else "unavailable",
        "reason": "portfolio/execution subsystem computes risk-reward from closed/open trade outcomes",
        "owner": "PortfolioManager / ExecutionManager",
    })
    availability.setdefault("expectancy", {
        "status": "available" if expectancy is not None else "unavailable",
        "reason": "expectancy = (win_rate × avg_win) − (loss_rate × avg_loss); needs win rate and both avg win/loss",
        "owner": "DashboardAnalyticsRouter / ExecutionManager",
    })
    availability.setdefault("edge", {
        "status": "available" if edge is not None else "unavailable",
        "reason": "edge = expectancy ÷ avg_loss; needs expectancy and average loss",
        "owner": "DashboardAnalyticsRouter / ExecutionManager",
    })
    payload["availability"] = availability

    return payload
