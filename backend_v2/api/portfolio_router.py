"""Portfolio endpoints — dedicated thin passthrough APIs for each widget.

ARCHITECTURE
------------
The router is a THIN layer. It performs NO business logic, NO calculations,
NO aggregation. The flow is strictly:

    Request
      ↓
    PortfolioService (read-model / projection)
      ↓
    portfolio_mapper (DTO translation)
      ↓
    Response

All calculations are owned by the authoritative domain engines:
    - PortfolioEngine (Layer 18): risk, greeks, exposure, correlation,
      concentration, portfolio summary
    - CapitalEngine (Layer 19): allocation, sizing, budget
    - PerformanceEngine (Layer 11): P/L analytics, drawdown, equity curve,
      win rate, profit factor, Sharpe, Sortino, Calmar, expectancy
    - OutcomeManager / OutcomeRepository (Layer 10): closed trades
    - ExecutionManager / PositionManager (Layer 9): open positions, broker orders
    - BrokerAccountService: funds / margins
    - ExplainabilityEngine + LearningEngine (Layer 16/14): AI insights
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query

from backend_v2.api import portfolio_mapper
from backend_v2.core.dependencies import get_portfolio_service

router = APIRouter()


@router.get("/portfolio/summary")
async def get_portfolio_summary(service=Depends(get_portfolio_service)):
    """Portfolio KPI strip + Portfolio Summary data (thin passthrough)."""
    return portfolio_mapper.map_summary(service.get_summary())


@router.get("/portfolio/open-positions")
async def get_open_positions(service=Depends(get_portfolio_service)):
    """Current active trades (thin passthrough)."""
    return portfolio_mapper.map_positions(service.get_open_positions())


@router.get("/portfolio/closed-trades")
async def get_closed_trades(service=Depends(get_portfolio_service)):
    """Completed trades / trading journal (thin passthrough)."""
    return portfolio_mapper.map_closed_trades(service.get_closed_trades())


@router.get("/portfolio/profit-loss")
async def get_profit_loss(service=Depends(get_portfolio_service)):
    """P/L analytics (thin passthrough)."""
    return portfolio_mapper.map_profit_loss(service.get_profit_loss())


@router.get("/portfolio/capital")
async def get_capital_allocation(service=Depends(get_portfolio_service)):
    """Capital allocation breakdown (thin passthrough)."""
    return portfolio_mapper.map_capital(service.get_capital())


@router.get("/portfolio/drawdown")
async def get_drawdown(service=Depends(get_portfolio_service)):
    """Drawdown metrics (thin passthrough)."""
    return portfolio_mapper.map_drawdown(service.get_drawdown())


@router.get("/portfolio/performance")
async def get_performance_metrics(service=Depends(get_portfolio_service)):
    """Professional trading statistics (thin passthrough)."""
    return portfolio_mapper.map_performance(service.get_performance())


@router.get("/portfolio/equity-curve")
async def get_equity_curve(
    timeframe: str | None = Query(default=None, description="1D,1W,1M,3M,6M,1Y,ALL"),
    service=Depends(get_portfolio_service),
):
    """Equity curve data points (thin passthrough).

    Timeframe filtering is owned by the backend (PerformanceEngine). The
    frontend never filters equity-curve points client-side.
    """
    return portfolio_mapper.map_equity_curve(service.get_equity_curve(timeframe=timeframe))


@router.get("/portfolio/risk")
async def get_portfolio_risk(service=Depends(get_portfolio_service)):
    """Portfolio risk metrics (thin passthrough)."""
    return portfolio_mapper.map_risk(service.get_risk())


@router.get("/portfolio/insights")
async def get_portfolio_insights(service=Depends(get_portfolio_service)):
    """AI-generated portfolio insights (thin passthrough)."""
    return portfolio_mapper.map_insights(service.get_ai_insights())


@router.get("/portfolio")
async def get_v2_portfolio(service=Depends(get_portfolio_service)):
    """Unified portfolio payload for the dashboard v2 frontend.

    Projection + DTO translation only. The service composes summary + open
    positions from authoritative broker/runtime state; the mapper converts
    naming/field layout. No aggregation or calculation in the router.
    """
    return portfolio_mapper.map_unified(service.get_unified())

