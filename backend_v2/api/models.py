from __future__ import annotations

from typing import Any, Dict, List, Optional

from pydantic import BaseModel


class HealthResponse(BaseModel):
    status: str
    components: Optional[Dict[str, Any]] = None


class GenericResponse(BaseModel):
    ok: bool
    data: Optional[Any] = None
    error: Optional[str] = None


class OptionChainAnalyticsResponse(BaseModel):
    symbol: str
    analytics: Dict[str, Any]


class SignalItem(BaseModel):
    symbol: str
    # `signal` is kept for backward compatibility; new code should use `action`.
    signal: str
    confidence: float
    timestamp: Optional[str] = None
    # Optional alias for newer API contract
    action: Optional[str] = None


class SignalsResponse(BaseModel):
    signals: List[SignalItem]


class ScannerControlResponse(BaseModel):
    status: str
    message: Optional[str] = None


class AiPatternsResponse(BaseModel):
    patterns: List[Dict[str, Any]]


class BrokerProfileResponse(BaseModel):
    profile: Dict[str, Any]


class PositionsResponse(BaseModel):
    positions: List[Dict[str, Any]]


class HoldingsResponse(BaseModel):
    holdings: List[Dict[str, Any]]


class AnalyticsResponse(BaseModel):
    """Analytics payload for GET /api/v1/dashboard/analytics.

    All trading-performance metrics are nullable because they may not
    be available yet (ownership is in the portfolio/execution subsystem).
    None means "data does not exist yet" — NEVER render it as a value.
    The availability map explains why each metric is absent.
    """

    netPnL: Optional[float] = None
    winRate: Optional[float] = None
    avgWin: Optional[float] = None
    avgLoss: Optional[float] = None
    riskReward: Optional[float] = None
    sharpe: Optional[float] = None
    drawdown: Optional[float] = None
    equityCurve: Optional[List[float]] = None
    winningTrades: Optional[int] = None
    # ── WS5 — Winning Edge: backend-owned expectancy & edge ──
    # expectancy: (win_rate * avg_win) - (loss_rate * avg_loss)
    # edge: expectancy per unit of average loss (edge ratio)
    expectancy: Optional[float] = None
    edge: Optional[float] = None
    analytics: Optional[Dict[str, Any]] = None
    availability: Optional[Dict[str, Any]] = None


# ────────────────────────────────────────────────────────────────
# Dashboard DTOs
# ────────────────────────────────────────────────────────────────


class PipelineFeedLatency(BaseModel):
    """Feed-level latency metadata — status, source, staleness."""

    status: str
    source: str
    age_ms: Optional[int] = None
    timestamp: Optional[str] = None


class PipelineBrokerLatency(BaseModel):
    """Broker (network) latency statistics from tick ring buffer."""

    avg_latency_ms: Optional[float] = None
    max_latency_ms: Optional[float] = None


class PipelineProcessingLatency(BaseModel):
    """Internal processing latency statistics from tick ring buffer."""

    avg_latency_ms: Optional[float] = None
    max_latency_ms: Optional[float] = None


class DashboardPipeline(BaseModel):
    """End-to-end pipeline latency breakdown for the dashboard header."""

    dashboard_service_ms: int
    feed: PipelineFeedLatency
    broker: PipelineBrokerLatency
    processing: PipelineProcessingLatency
    samples: int


class DataStatus(BaseModel):
    """Per-field health indicator for dashboard data sources."""

    capital: str
    dailyPnL: str
    availableMargin: str
    nifty: str
    bankNifty: str
    sensex: str
    finnifty: str
    midcpnifty: str
    bankex: str
    latencyMs: str
    aiVersion: str
    data_source: str
    feed_status: str


class DashboardHeaderResponse(BaseModel):
    """Structured response model for GET /api/v1/dashboard/header.

    Provides typed, documented fields for the UI header component,
    including market status, index quotes, broker account summary,
    data freshness, and pipeline latency breakdown.

    The optional `snapshot_source` field indicates whether the market
    data originated from LIVE, CACHE, or DISK, enabling the frontend
    to display the appropriate status indicators.
    """

    capital: Optional[float] = None
    dailyPnL: Optional[float] = None
    availableMargin: Optional[float] = None
    marketStatus: str
    nifty: Optional[float] = None
    bankNifty: Optional[float] = None
    sensex: Optional[float] = None
    finnifty: Optional[float] = None
    midcpnifty: Optional[float] = None
    bankex: Optional[float] = None
    aiVersion: Optional[str] = None
    brokerStatus: Optional[str] = None
    latencyMs: int
    currentTime: str
    feed_status: str
    data_source: str
    quote_timestamp: Optional[str] = None
    market_open: bool
    data_status: DataStatus
    pipeline: DashboardPipeline
    snapshot_source: Optional[str] = None  # new optional field