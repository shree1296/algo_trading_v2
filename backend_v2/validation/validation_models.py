"""Pydantic models for Production Validation Harness results.

All validation outputs are strongly typed for consistent report generation
and downstream consumption.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any


class ValidationStatus(str, Enum):
    """Standard validation result statuses."""
    PASS = "PASS"
    FAIL = "FAIL"
    WARNING = "WARNING"
    SKIPPED = "SKIPPED"
    MISSING = "MISSING"


class EventBusValidationStatus(str, Enum):
    """EventBus-specific validation result statuses."""
    PASS = "PASS"
    FAIL = "FAIL"
    MISSING_SUBSCRIBER = "MISSING SUBSCRIBER"
    MISSING_PUBLISHER = "MISSING PUBLISHER"
    DUPLICATE_SUBSCRIBER = "DUPLICATE SUBSCRIBER"
    ORPHAN_EVENT = "ORPHAN EVENT"


@dataclass
class LayerValidationResult:
    """Validation result for a single production layer."""
    layer_name: str
    layer_number: str  # e.g. "Layer 1", "Layer 8.5"
    service_owner: str | None
    initialized: bool | None
    running: bool | None
    event_subscriptions: list[str] = field(default_factory=list)
    event_publishers: list[str] = field(default_factory=list)
    heartbeat: bool | None = None
    runtime_status: str | None = None
    input_timestamp: str | None = None
    output_timestamp: str | None = None
    latency_ms: float | None = None
    trace_id: str | None = None
    event_id: str | None = None
    payload_summary: dict[str, Any] | None = None
    status: ValidationStatus = ValidationStatus.PASS
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


@dataclass
class EventBusValidationResult:
    """Validation result for a single EventBus event flow."""
    event_type: str
    publisher_layer: str | None
    subscriber_count: int
    subscriber_layers: list[str] = field(default_factory=list)
    received: bool | None = None
    processed: bool | None = None
    published_next: list[str] = field(default_factory=list)
    status: EventBusValidationStatus = EventBusValidationStatus.PASS
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


@dataclass
class ApiValidationResult:
    """Validation result for a single API endpoint."""
    endpoint: str
    method: str
    backend_owner: str | None
    expected_service: str | None
    expected_eventbus_event: str | None
    realtime: bool | None = None
    polling: bool | None = None
    websocket: bool | None = None
    response_schema_valid: bool | None = None
    http_status: int | None = None
    latency_ms: float | None = None
    missing_fields: list[str] = field(default_factory=list)
    derived_fields: list[str] = field(default_factory=list)
    hardcoded_values: list[str] = field(default_factory=list)
    status: ValidationStatus = ValidationStatus.PASS
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


@dataclass
class OwnershipValidationResult:
    """Validation result for a single widget field ownership chain."""
    widget: str
    field: str
    hook: str | None = None
    api_endpoint: str | None = None
    backend_service: str | None = None
    runtime_owner: str | None = None
    eventbus_event: str | None = None
    producer_layer: str | None = None
    chain_complete: bool = False
    status: ValidationStatus = ValidationStatus.PASS
    errors: list[str] = field(default_factory=list)


@dataclass
class RuntimeContext:
    """Holds references to the live application runtime for in-process validation.

    When running inside a FastAPI server (LIVE mode), validators use these
    references to inspect the real runtime. When None (OFFLINE mode), validators
    perform static analysis only and never claim production failures.
    """
    mode: str = "OFFLINE"  # "OFFLINE" | "LIVE"
    fastapi_app: Any = None
    lifecycle_manager: Any = None
    service_registry: Any = None
    dependency_container: Any = None
    event_bus: Any = None
    scheduler: Any = None
    runtime_manager: Any = None

    @property
    def is_live(self) -> bool:
        return self.mode == "LIVE" and self.lifecycle_manager is not None

    @property
    def is_offline(self) -> bool:
        return not self.is_live


@dataclass
class ValidationReport:
    """Complete validation report containing all results."""
    timestamp: str = field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )
    runtime_results: list[LayerValidationResult] = field(default_factory=list)
    eventbus_results: list[EventBusValidationResult] = field(default_factory=list)
    api_results: list[ApiValidationResult] = field(default_factory=list)
    ownership_results: list[OwnershipValidationResult] = field(default_factory=list)
    trace_results: list[Any] = field(default_factory=list)
    summary: dict[str, Any] = field(default_factory=dict)
    readiness_score: float | None = None
    readiness_verdict: str | None = None
    runtime_context: RuntimeContext | None = None


# ── Known layer definitions (canonical, used by validators) ──────────

LAYER_DEFINITIONS: list[dict[str, Any]] = [
    {"number": "Layer 1", "name": "Market Feed", "service_key": "market_feed",
     "events_subscribed": ["TICK_UPDATE_EVENT"],
     "events_published": ["TICK_UPDATE_EVENT", "OPTION_CHAIN_UPDATED_EVENT", "MARKET_OPEN", "MARKET_CLOSE"]},
    {"number": "Layer 2", "name": "Runtime Orchestration", "service_key": "runtime_manager",
     "events_subscribed": [],
     "events_published": []},
    {"number": "Layer 3", "name": "Option Chain", "service_key": "option_chain_manager",
     "events_subscribed": ["OPTION_CHAIN_UPDATED_EVENT"],
     "events_published": ["OPTION_CHAIN_UPDATED_EVENT", "PCR_COMPUTED", "MAX_PAIN_COMPUTED",
                          "GAMMA_COMPUTED", "OI_BUILDUP_COMPUTED"]},
    {"number": "Layer 4", "name": "Feature Engineering", "service_key": "feature_manager",
     "events_subscribed": ["TICK_UPDATE_EVENT", "OPTION_CHAIN_UPDATED_EVENT"],
     "events_published": ["FEATURE_VECTOR_UPDATED_EVENT"]},
    {"number": "Layer 5", "name": "Scanner", "service_key": "scanner_manager",
     "events_subscribed": ["FEATURE_VECTOR_UPDATED_EVENT"],
     "events_published": ["SCAN_STARTED", "SCANNER_CANDIDATE_EVENT", "SCAN_COMPLETED",
                          "SCANNER_PROGRESS_EVENT", "SCANNER_REJECT_EVENT"]},
    {"number": "Layer 6", "name": "Probability", "service_key": "probability_manager",
     "events_subscribed": ["SCANNER_CANDIDATE_EVENT"],
     "events_published": ["PROBABILITY_UPDATED_EVENT", "PROBABILITY_ENGINE_FAILED"]},
    {"number": "Layer 7", "name": "Brain / Signal", "service_key": "signal_manager",
     "events_subscribed": ["PROBABILITY_UPDATED_EVENT"],
     "events_published": ["SIGNAL_GENERATED_EVENT"]},
    {"number": "Layer 8", "name": "Risk", "service_key": "risk_manager",
     "events_subscribed": ["SIGNAL_GENERATED_EVENT"],
     "events_published": ["RISK_ENGINE_INVOKED", "RISK_APPROVED_EVENT", "RISK_BLOCKED_EVENT"]},
    {"number": "Layer 8.5", "name": "Liquidity", "service_key": "liquidity_filter",
     "events_subscribed": ["RISK_APPROVED_EVENT"],
     "events_published": ["LIQUIDITY_CHECKED_EVENT", "LIQUIDITY_APPROVED_EVENT", "LIQUIDITY_REJECTED_EVENT"]},
    # Layer 19 = SOLE capital authority (CAP-003 / C2 disposition).
    # Canonical DI service_key is ``capital_engine`` (produces the typed
    # CapitalAllocationResult). The legacy ``capital_orchestrator`` event-bridge
    # and its CAPITAL_ALLOCATED/REJECTED events are DEPRECATED / NON-LIVE and
    # are therefore NOT listed as subscribers or publishers here.
    {"number": "Layer 19", "name": "Capital", "service_key": "capital_engine",
     "events_subscribed": [],
     "events_published": []},
    {"number": "Layer 18", "name": "Portfolio", "service_key": "portfolio_manager",
     "events_subscribed": ["PORTFOLIO_SUMMARY_EVENT"],
     "events_published": ["PORTFOLIO_SUMMARY_EVENT", "PORTFOLIO_UPDATED_EVENT"]},
    {"number": "Layer 9", "name": "Execution", "service_key": "execution_manager",
     "events_subscribed": ["RISK_APPROVED_EVENT", "ORDER_FILLED_EVENT", "ORDER_REJECTED_EVENT", "ORDER_CANCELLED_EVENT"],
     "events_published": ["ORDER_SUBMITTED_EVENT", "ORDER_EXECUTED_EVENT", "EXECUTION_CREATED_EVENT",
                          "POSITION_OPENED_EVENT", "AUTO_TRADING_BLOCKED_EVENT"]},
    {"number": "Layer 10", "name": "Outcome", "service_key": "outcome_runtime",
     "events_subscribed": ["TRADE_EXECUTED_EVENT", "POSITION_CLOSED_EVENT", "PREDICTION_EVALUATED_EVENT"],
     "events_published": []},
    {"number": "Layer 14", "name": "Learning", "service_key": "learning_runtime",
     "events_subscribed": ["ANALYTICS_UPDATED_EVENT", "PATTERN_LIBRARY_UPDATED_EVENT"],
     "events_published": ["TRADE_RECORDED", "MODEL_UPDATED", "EDGE_RECALCULATED"]},
]

# ── Known API endpoints (canonical) ─────────────────────────────────

API_DEFINITIONS: list[dict[str, Any]] = [
    {"endpoint": "/api/v1/scanner/current-decision", "method": "GET",
     "backend_owner": "CurrentDecisionService", "expected_service": "current_decision_service",
     "expected_eventbus_event": "SIGNAL_GENERATED_EVENT", "realtime": False, "polling": True, "websocket": False},
    {"endpoint": "/api/v1/signals/live", "method": "GET",
     "backend_owner": "SignalManager", "expected_service": "signal_manager",
     "expected_eventbus_event": "SIGNAL_GENERATED_EVENT", "realtime": False, "polling": True, "websocket": False},
    {"endpoint": "/api/v1/option-chain/analytics", "method": "GET",
     "backend_owner": "OptionChainManager", "expected_service": "option_chain_manager",
     "expected_eventbus_event": "OPTION_CHAIN_UPDATED_EVENT", "realtime": False, "polling": True, "websocket": False},
    {"endpoint": "/api/v1/dashboard/header", "method": "GET",
     "backend_owner": "DashboardHeaderService", "expected_service": "dashboard_header_service",
     "expected_eventbus_event": "TICK_UPDATE_EVENT", "realtime": False, "polling": True, "websocket": False},
    {"endpoint": "/api/v1/broker/connection-status", "method": "GET",
     "backend_owner": "BrokerStatusService", "expected_service": "broker_status_service",
     "expected_eventbus_event": None, "realtime": False, "polling": True, "websocket": False},
    {"endpoint": "/api/v1/dashboard/analytics", "method": "GET",
     "backend_owner": "AnalyticsManager", "expected_service": "analytics_manager",
     "expected_eventbus_event": "TRADE_RECORDED", "realtime": False, "polling": True, "websocket": False},
    {"endpoint": "/api/v1/shadow/dashboard", "method": "GET",
     "backend_owner": "ShadowDashboardService", "expected_service": "shadow_dashboard_service",
     "expected_eventbus_event": None, "realtime": False, "polling": True, "websocket": False},
    {"endpoint": "/api/v1/system/health", "method": "GET",
     "backend_owner": "HealthManager", "expected_service": "health_manager",
     "expected_eventbus_event": None, "realtime": False, "polling": True, "websocket": False},
    {"endpoint": "/api/v2/ws/bot-log", "method": "WEBSOCKET",
     "backend_owner": "BotLogService", "expected_service": "bot_log_service",
     "expected_eventbus_event": None, "realtime": True, "polling": False, "websocket": True},
    {"endpoint": "/api/v2/portfolio", "method": "GET",
     "backend_owner": "PortfolioManager", "expected_service": "portfolio_manager",
     "expected_eventbus_event": "PORTFOLIO_SUMMARY_EVENT", "realtime": False, "polling": True, "websocket": False},
    {"endpoint": "/api/v2/portfolio/summary", "method": "GET",
     "backend_owner": "PortfolioService", "expected_service": "portfolio_service",
     "expected_eventbus_event": "PORTFOLIO_SUMMARY_EVENT", "realtime": False, "polling": True, "websocket": False},
    {"endpoint": "/api/v2/portfolio/open-positions", "method": "GET",
     "backend_owner": "PortfolioService", "expected_service": "portfolio_service",
     "expected_eventbus_event": "POSITION_OPENED_EVENT", "realtime": False, "polling": True, "websocket": False},
    {"endpoint": "/api/v2/portfolio/closed-trades", "method": "GET",
     "backend_owner": "PortfolioService", "expected_service": "portfolio_service",
     "expected_eventbus_event": "TRADE_EXECUTED_EVENT", "realtime": False, "polling": True, "websocket": False},
    {"endpoint": "/api/v2/portfolio/profit-loss", "method": "GET",
     "backend_owner": "PerformanceEngine", "expected_service": "performance_engine",
     "expected_eventbus_event": "ANALYTICS_UPDATED_EVENT", "realtime": False, "polling": True, "websocket": False},
    {"endpoint": "/api/v2/portfolio/capital", "method": "GET",
     "backend_owner": "CapitalEngine", "expected_service": "capital_engine",
     "expected_eventbus_event": None, "realtime": False, "polling": True, "websocket": False},
    {"endpoint": "/api/v2/portfolio/drawdown", "method": "GET",
     "backend_owner": "PerformanceEngine", "expected_service": "performance_engine",
     "expected_eventbus_event": "ANALYTICS_UPDATED_EVENT", "realtime": False, "polling": True, "websocket": False},
    {"endpoint": "/api/v2/portfolio/performance", "method": "GET",
     "backend_owner": "PerformanceEngine", "expected_service": "performance_engine",
     "expected_eventbus_event": "ANALYTICS_UPDATED_EVENT", "realtime": False, "polling": True, "websocket": False},
    {"endpoint": "/api/v2/portfolio/equity-curve", "method": "GET",
     "backend_owner": "PerformanceEngine", "expected_service": "performance_engine",
     "expected_eventbus_event": "ANALYTICS_UPDATED_EVENT", "realtime": False, "polling": True, "websocket": False},
    {"endpoint": "/api/v2/portfolio/risk", "method": "GET",
     "backend_owner": "RiskEngine", "expected_service": "risk_engine",
     "expected_eventbus_event": "RISK_ENGINE_INVOKED", "realtime": False, "polling": True, "websocket": False},
    {"endpoint": "/api/v2/portfolio/insights", "method": "GET",
     "backend_owner": "PortfolioAIEngine", "expected_service": "portfolio_service",
     "expected_eventbus_event": "PORTFOLIO_UPDATED_EVENT", "realtime": False, "polling": True, "websocket": False},
    {"endpoint": "/api/v1/monitoring/health", "method": "GET",
     "backend_owner": "MonitoringEngine", "expected_service": "monitoring_engine",
     "expected_eventbus_event": None, "realtime": False, "polling": True, "websocket": False},
]

# ── Known widget ownership chains (from RUNTIME_MAPPING.md) ────────

OWNERSHIP_DEFINITIONS: list[dict[str, Any]] = [
    # Current Decision
    {"widget": "CurrentDecision", "field": "symbol", "hook": "useCurrentDecision",
     "api": "/api/v1/scanner/current-decision", "service": "current_decision_service",
    "runtime_owner": "current_decision_service", "event": "SIGNAL_GENERATED_EVENT", "layer": "Brain / Signal"},
    {"widget": "CurrentDecision", "field": "instrument", "hook": "useCurrentDecision",
     "api": "/api/v1/scanner/current-decision", "service": "current_decision_service",
    "runtime_owner": "current_decision_service", "event": "SIGNAL_GENERATED_EVENT", "layer": "Brain / Signal"},
    {"widget": "CurrentDecision", "field": "action", "hook": "useCurrentDecision",
     "api": "/api/v1/scanner/current-decision", "service": "current_decision_service",
    "runtime_owner": "current_decision_service", "event": "SIGNAL_GENERATED_EVENT", "layer": "Brain / Signal"},
    {"widget": "CurrentDecision", "field": "probability", "hook": "useCurrentDecision",
     "api": "/api/v1/scanner/current-decision", "service": "current_decision_service",
    "runtime_owner": "current_decision_service", "event": "PROBABILITY_UPDATED_EVENT", "layer": "Probability"},
    {"widget": "CurrentDecision", "field": "confidence", "hook": "useCurrentDecision",
     "api": "/api/v1/scanner/current-decision", "service": "current_decision_service",
    "runtime_owner": "current_decision_service", "event": "PROBABILITY_UPDATED_EVENT", "layer": "Probability"},
    {"widget": "CurrentDecision", "field": "risk", "hook": "useCurrentDecision",
     "api": "/api/v1/scanner/current-decision", "service": "current_decision_service",
    "runtime_owner": "current_decision_service", "event": "RISK_APPROVED_EVENT", "layer": "Risk"},
    {"widget": "CurrentDecision", "field": "brainScore", "hook": "useCurrentDecision",
     "api": "/api/v1/scanner/current-decision", "service": "current_decision_service",
    "runtime_owner": "current_decision_service", "event": "PROBABILITY_UPDATED_EVENT", "layer": "Probability"},
    {"widget": "CurrentDecision", "field": "scannerScore", "hook": "useCurrentDecision",
     "api": "/api/v1/scanner/current-decision", "service": "current_decision_service",
    "runtime_owner": "current_decision_service", "event": "PROBABILITY_UPDATED_EVENT", "layer": "Probability"},
    {"widget": "CurrentDecision", "field": "executionStatus", "hook": "useCurrentDecision",
     "api": "/api/v1/scanner/current-decision", "service": "current_decision_service",
    "runtime_owner": "current_decision_service", "event": "EXECUTION_CREATED_EVENT", "layer": "Execution"},
    {"widget": "CurrentDecision", "field": "rejectedBy", "hook": "useCurrentDecision",
     "api": "/api/v1/scanner/current-decision", "service": "current_decision_service",
    "runtime_owner": "current_decision_service", "event": "RISK_BLOCKED_EVENT", "layer": "Risk"},
    {"widget": "CurrentDecision", "field": "rejectionRule", "hook": "useCurrentDecision",
     "api": "/api/v1/scanner/current-decision", "service": "current_decision_service",
    "runtime_owner": "current_decision_service", "event": "RISK_BLOCKED_EVENT", "layer": "Risk"},
    {"widget": "CurrentDecision", "field": "rejectionReason", "hook": "useCurrentDecision",
     "api": "/api/v1/scanner/current-decision", "service": "current_decision_service",
    "runtime_owner": "current_decision_service", "event": "RISK_BLOCKED_EVENT", "layer": "Risk"},
    {"widget": "CurrentDecision", "field": "traceId", "hook": "useCurrentDecision",
     "api": "/api/v1/scanner/current-decision", "service": "current_decision_service",
    "runtime_owner": "current_decision_service", "event": "SIGNAL_GENERATED_EVENT", "layer": "Brain / Signal"},
    {"widget": "CurrentDecision", "field": "latencyMs", "hook": "useCurrentDecision",
     "api": "/api/v1/scanner/current-decision", "service": "current_decision_service",
    "runtime_owner": "current_decision_service", "event": "SIGNAL_GENERATED_EVENT", "layer": "Brain / Signal"},
    {"widget": "CurrentDecision", "field": "pipeline", "hook": "useCurrentDecision",
     "api": "/api/v1/scanner/current-decision", "service": "current_decision_service",
    "runtime_owner": "current_decision_service", "event": None, "layer": "Brain / Signal"},
    # Scanner Leaderboard
    {"widget": "LiveScannerLeaderboard", "field": "candidates", "hook": "useScannerLeaderboard",
    "api": "WebSocket Stream", "service": "scanner_manager",
    "runtime_owner": "scanner_manager", "event": "SCANNER_CANDIDATE_EVENT", "layer": "Scanner"},
    # Portfolio
    {"widget": "PortfolioSummary", "field": "equity", "hook": "usePortfolio",
    "api": "/api/v2/portfolio", "service": "portfolio_manager",
    "runtime_owner": "portfolio_manager", "event": None, "layer": "Portfolio"},
    {"widget": "PortfolioSummary", "field": "dailyPnl", "hook": "usePortfolio",
    "api": "/api/v2/portfolio", "service": "portfolio_manager",
    "runtime_owner": "portfolio_manager", "event": None, "layer": "Portfolio"},
    # ── Portfolio & Performance Page (11 widgets) ──────────────────────────
    # Workstream 1: Portfolio KPI Strip
    {"widget": "PortfolioKPIBar", "field": "portfolioValue", "hook": "usePortfolioSummary",
     "api": "/api/v2/portfolio/summary", "service": "portfolio_service",
     "runtime_owner": "portfolio_service", "event": "PORTFOLIO_SUMMARY_EVENT", "layer": "Portfolio"},
    {"widget": "PortfolioKPIBar", "field": "todayPnl", "hook": "usePortfolioSummary",
     "api": "/api/v2/portfolio/summary", "service": "portfolio_service",
     "runtime_owner": "portfolio_service", "event": "PORTFOLIO_SUMMARY_EVENT", "layer": "Portfolio"},
{"widget": "PortfolioKPIBar", "field": "availableCapital", "hook": "usePortfolioSummary",
     "api": "/api/v2/portfolio/summary", "service": "portfolio_service",
     "runtime_owner": "portfolio_service", "event": None, "layer": "Capital"},
    {"widget": "PortfolioKPIBar", "field": "usedMargin", "hook": "usePortfolioSummary",
     "api": "/api/v2/portfolio/summary", "service": "portfolio_service",
     "runtime_owner": "portfolio_service", "event": None, "layer": "Capital"},
    {"widget": "PortfolioKPIBar", "field": "riskUtilization", "hook": "usePortfolioSummary",
     "api": "/api/v2/portfolio/summary", "service": "portfolio_service",
     "runtime_owner": "portfolio_service", "event": "RISK_ENGINE_INVOKED", "layer": "Risk"},
    {"widget": "PortfolioKPIBar", "field": "winRate", "hook": "usePortfolioSummary",
     "api": "/api/v2/portfolio/summary", "service": "performance_engine",
     "runtime_owner": "performance_engine", "event": "ANALYTICS_UPDATED_EVENT", "layer": "Learning"},
    {"widget": "PortfolioKPIBar", "field": "profitFactor", "hook": "usePortfolioSummary",
     "api": "/api/v2/portfolio/summary", "service": "performance_engine",
     "runtime_owner": "performance_engine", "event": "ANALYTICS_UPDATED_EVENT", "layer": "Learning"},
    {"widget": "PortfolioKPIBar", "field": "openPositions", "hook": "usePortfolioSummary",
     "api": "/api/v2/portfolio/summary", "service": "portfolio_service",
     "runtime_owner": "portfolio_service", "event": "POSITION_OPENED_EVENT", "layer": "Execution"},
    {"widget": "PortfolioKPIBar", "field": "weeklyPnl", "hook": "usePortfolioSummary",
     "api": "/api/v2/portfolio/summary", "service": "performance_engine",
     "runtime_owner": "performance_engine", "event": "ANALYTICS_UPDATED_EVENT", "layer": "Learning"},
    {"widget": "PortfolioKPIBar", "field": "monthlyPnl", "hook": "usePortfolioSummary",
     "api": "/api/v2/portfolio/summary", "service": "performance_engine",
     "runtime_owner": "performance_engine", "event": "ANALYTICS_UPDATED_EVENT", "layer": "Learning"},
    # Workstream 2: Open Positions
    {"widget": "OpenPositionsPanel", "field": "symbol", "hook": "useOpenPositions",
     "api": "/api/v2/portfolio/open-positions", "service": "portfolio_service",
     "runtime_owner": "portfolio_service", "event": "POSITION_OPENED_EVENT", "layer": "Execution"},
    {"widget": "OpenPositionsPanel", "field": "direction", "hook": "useOpenPositions",
     "api": "/api/v2/portfolio/open-positions", "service": "portfolio_service",
     "runtime_owner": "portfolio_service", "event": "POSITION_OPENED_EVENT", "layer": "Execution"},
    {"widget": "OpenPositionsPanel", "field": "quantity", "hook": "useOpenPositions",
     "api": "/api/v2/portfolio/open-positions", "service": "portfolio_service",
     "runtime_owner": "portfolio_service", "event": "POSITION_OPENED_EVENT", "layer": "Execution"},
    {"widget": "OpenPositionsPanel", "field": "averageEntry", "hook": "useOpenPositions",
     "api": "/api/v2/portfolio/open-positions", "service": "portfolio_service",
     "runtime_owner": "portfolio_service", "event": "POSITION_OPENED_EVENT", "layer": "Execution"},
    {"widget": "OpenPositionsPanel", "field": "currentPrice", "hook": "useOpenPositions",
     "api": "/api/v2/portfolio/open-positions", "service": "portfolio_service",
     "runtime_owner": "portfolio_service", "event": "TICK_UPDATE_EVENT", "layer": "Market Feed"},
    {"widget": "OpenPositionsPanel", "field": "unrealizedPnl", "hook": "useOpenPositions",
     "api": "/api/v2/portfolio/open-positions", "service": "portfolio_service",
     "runtime_owner": "portfolio_service", "event": "PORTFOLIO_SUMMARY_EVENT", "layer": "Portfolio"},
    {"widget": "OpenPositionsPanel", "field": "todayPnl", "hook": "useOpenPositions",
     "api": "/api/v2/portfolio/open-positions", "service": "portfolio_service",
     "runtime_owner": "portfolio_service", "event": "PORTFOLIO_SUMMARY_EVENT", "layer": "Portfolio"},
    {"widget": "OpenPositionsPanel", "field": "target", "hook": "useOpenPositions",
     "api": "/api/v2/portfolio/open-positions", "service": "portfolio_service",
     "runtime_owner": "portfolio_service", "event": "POSITION_OPENED_EVENT", "layer": "Execution"},
    {"widget": "OpenPositionsPanel", "field": "stop", "hook": "useOpenPositions",
     "api": "/api/v2/portfolio/open-positions", "service": "portfolio_service",
     "runtime_owner": "portfolio_service", "event": "POSITION_OPENED_EVENT", "layer": "Execution"},
    {"widget": "OpenPositionsPanel", "field": "holdingTime", "hook": "useOpenPositions",
     "api": "/api/v2/portfolio/open-positions", "service": "portfolio_service",
     "runtime_owner": "portfolio_service", "event": "PORTFOLIO_SUMMARY_EVENT", "layer": "Portfolio"},
    {"widget": "OpenPositionsPanel", "field": "risk", "hook": "useOpenPositions",
     "api": "/api/v2/portfolio/open-positions", "service": "risk_engine",
     "runtime_owner": "risk_engine", "event": "RISK_ENGINE_INVOKED", "layer": "Risk"},
    {"widget": "OpenPositionsPanel", "field": "status", "hook": "useOpenPositions",
     "api": "/api/v2/portfolio/open-positions", "service": "portfolio_service",
     "runtime_owner": "portfolio_service", "event": "POSITION_OPENED_EVENT", "layer": "Execution"},
    # Workstream 3: Portfolio Summary
    {"widget": "PortfolioSummaryPanel", "field": "portfolioValue", "hook": "usePortfolioSummary",
     "api": "/api/v2/portfolio/summary", "service": "portfolio_service",
     "runtime_owner": "portfolio_service", "event": "PORTFOLIO_SUMMARY_EVENT", "layer": "Portfolio"},
{"widget": "PortfolioSummaryPanel", "field": "availableCapital", "hook": "usePortfolioSummary",
     "api": "/api/v2/portfolio/summary", "service": "capital_engine",
     "runtime_owner": "capital_engine", "event": None, "layer": "Capital"},
    {"widget": "PortfolioSummaryPanel", "field": "usedMargin", "hook": "usePortfolioSummary",
     "api": "/api/v2/portfolio/summary", "service": "capital_engine",
     "runtime_owner": "capital_engine", "event": None, "layer": "Capital"},
    {"widget": "PortfolioSummaryPanel", "field": "exposure", "hook": "usePortfolioSummary",
     "api": "/api/v2/portfolio/summary", "service": "portfolio_service",
     "runtime_owner": "portfolio_service", "event": "PORTFOLIO_SUMMARY_EVENT", "layer": "Portfolio"},
    {"widget": "PortfolioSummaryPanel", "field": "winRate", "hook": "usePortfolioSummary",
     "api": "/api/v2/portfolio/summary", "service": "performance_engine",
     "runtime_owner": "performance_engine", "event": "ANALYTICS_UPDATED_EVENT", "layer": "Learning"},
    {"widget": "PortfolioSummaryPanel", "field": "profitFactor", "hook": "usePortfolioSummary",
     "api": "/api/v2/portfolio/summary", "service": "performance_engine",
     "runtime_owner": "performance_engine", "event": "ANALYTICS_UPDATED_EVENT", "layer": "Learning"},
    {"widget": "PortfolioSummaryPanel", "field": "todayPnl", "hook": "usePortfolioSummary",
     "api": "/api/v2/portfolio/summary", "service": "performance_engine",
     "runtime_owner": "performance_engine", "event": "ANALYTICS_UPDATED_EVENT", "layer": "Learning"},
    {"widget": "PortfolioSummaryPanel", "field": "openPositions", "hook": "usePortfolioSummary",
     "api": "/api/v2/portfolio/summary", "service": "portfolio_service",
     "runtime_owner": "portfolio_service", "event": "POSITION_OPENED_EVENT", "layer": "Execution"},
    # Workstream 4: Closed Trades
    {"widget": "ClosedTradesPanel", "field": "exitTime", "hook": "useClosedTrades",
     "api": "/api/v2/portfolio/closed-trades", "service": "outcome_runtime",
     "runtime_owner": "outcome_runtime", "event": "TRADE_EXECUTED_EVENT", "layer": "Outcome"},
    {"widget": "ClosedTradesPanel", "field": "symbol", "hook": "useClosedTrades",
     "api": "/api/v2/portfolio/closed-trades", "service": "outcome_runtime",
     "runtime_owner": "outcome_runtime", "event": "TRADE_EXECUTED_EVENT", "layer": "Outcome"},
    {"widget": "ClosedTradesPanel", "field": "strategy", "hook": "useClosedTrades",
     "api": "/api/v2/portfolio/closed-trades", "service": "outcome_runtime",
     "runtime_owner": "outcome_runtime", "event": "TRADE_EXECUTED_EVENT", "layer": "Outcome"},
    {"widget": "ClosedTradesPanel", "field": "quantity", "hook": "useClosedTrades",
     "api": "/api/v2/portfolio/closed-trades", "service": "outcome_runtime",
     "runtime_owner": "outcome_runtime", "event": "TRADE_EXECUTED_EVENT", "layer": "Outcome"},
    {"widget": "ClosedTradesPanel", "field": "profitLoss", "hook": "useClosedTrades",
     "api": "/api/v2/portfolio/closed-trades", "service": "outcome_runtime",
     "runtime_owner": "outcome_runtime", "event": "TRADE_EXECUTED_EVENT", "layer": "Outcome"},
    {"widget": "ClosedTradesPanel", "field": "result", "hook": "useClosedTrades",
     "api": "/api/v2/portfolio/closed-trades", "service": "outcome_runtime",
     "runtime_owner": "outcome_runtime", "event": "TRADE_EXECUTED_EVENT", "layer": "Outcome"},
    {"widget": "ClosedTradesPanel", "field": "holdingTime", "hook": "useClosedTrades",
     "api": "/api/v2/portfolio/closed-trades", "service": "outcome_runtime",
     "runtime_owner": "outcome_runtime", "event": "TRADE_EXECUTED_EVENT", "layer": "Outcome"},
    {"widget": "ClosedTradesPanel", "field": "reason", "hook": "useClosedTrades",
     "api": "/api/v2/portfolio/closed-trades", "service": "outcome_runtime",
     "runtime_owner": "outcome_runtime", "event": "TRADE_EXECUTED_EVENT", "layer": "Outcome"},
    # Workstream 5: P/L Analytics
    {"widget": "PnLAnalyticsPanel", "field": "todayPnl", "hook": "useProfitLossAnalytics",
     "api": "/api/v2/portfolio/profit-loss", "service": "performance_engine",
     "runtime_owner": "performance_engine", "event": "ANALYTICS_UPDATED_EVENT", "layer": "Learning"},
    {"widget": "PnLAnalyticsPanel", "field": "weeklyPnl", "hook": "useProfitLossAnalytics",
     "api": "/api/v2/portfolio/profit-loss", "service": "performance_engine",
     "runtime_owner": "performance_engine", "event": "ANALYTICS_UPDATED_EVENT", "layer": "Learning"},
    {"widget": "PnLAnalyticsPanel", "field": "monthlyPnl", "hook": "useProfitLossAnalytics",
     "api": "/api/v2/portfolio/profit-loss", "service": "performance_engine",
     "runtime_owner": "performance_engine", "event": "ANALYTICS_UPDATED_EVENT", "layer": "Learning"},
    {"widget": "PnLAnalyticsPanel", "field": "yearlyPnl", "hook": "useProfitLossAnalytics",
     "api": "/api/v2/portfolio/profit-loss", "service": "performance_engine",
     "runtime_owner": "performance_engine", "event": "ANALYTICS_UPDATED_EVENT", "layer": "Learning"},
    {"widget": "PnLAnalyticsPanel", "field": "grossProfit", "hook": "useProfitLossAnalytics",
     "api": "/api/v2/portfolio/profit-loss", "service": "performance_engine",
     "runtime_owner": "performance_engine", "event": "ANALYTICS_UPDATED_EVENT", "layer": "Learning"},
    {"widget": "PnLAnalyticsPanel", "field": "grossLoss", "hook": "useProfitLossAnalytics",
     "api": "/api/v2/portfolio/profit-loss", "service": "performance_engine",
     "runtime_owner": "performance_engine", "event": "ANALYTICS_UPDATED_EVENT", "layer": "Learning"},
    {"widget": "PnLAnalyticsPanel", "field": "averageWin", "hook": "useProfitLossAnalytics",
     "api": "/api/v2/portfolio/profit-loss", "service": "performance_engine",
     "runtime_owner": "performance_engine", "event": "ANALYTICS_UPDATED_EVENT", "layer": "Learning"},
    {"widget": "PnLAnalyticsPanel", "field": "averageLoss", "hook": "useProfitLossAnalytics",
     "api": "/api/v2/portfolio/profit-loss", "service": "performance_engine",
     "runtime_owner": "performance_engine", "event": "ANALYTICS_UPDATED_EVENT", "layer": "Learning"},
    {"widget": "PnLAnalyticsPanel", "field": "largestWin", "hook": "useProfitLossAnalytics",
     "api": "/api/v2/portfolio/profit-loss", "service": "performance_engine",
     "runtime_owner": "performance_engine", "event": "ANALYTICS_UPDATED_EVENT", "layer": "Learning"},
    {"widget": "PnLAnalyticsPanel", "field": "largestLoss", "hook": "useProfitLossAnalytics",
     "api": "/api/v2/portfolio/profit-loss", "service": "performance_engine",
     "runtime_owner": "performance_engine", "event": "ANALYTICS_UPDATED_EVENT", "layer": "Learning"},
    {"widget": "PnLAnalyticsPanel", "field": "expectancy", "hook": "useProfitLossAnalytics",
     "api": "/api/v2/portfolio/profit-loss", "service": "performance_engine",
     "runtime_owner": "performance_engine", "event": "ANALYTICS_UPDATED_EVENT", "layer": "Learning"},
    # Workstream 6: Capital Allocation
{"widget": "CapitalAllocationPanel", "field": "availableCapital", "hook": "useCapitalAllocation",
     "api": "/api/v2/portfolio/capital", "service": "capital_engine",
     "runtime_owner": "capital_engine", "event": None, "layer": "Capital"},
    {"widget": "CapitalAllocationPanel", "field": "usedMargin", "hook": "useCapitalAllocation",
     "api": "/api/v2/portfolio/capital", "service": "capital_engine",
     "runtime_owner": "capital_engine", "event": None, "layer": "Capital"},
    {"widget": "CapitalAllocationPanel", "field": "sectorAllocation", "hook": "useCapitalAllocation",
     "api": "/api/v2/portfolio/capital", "service": "portfolio_service",
     "runtime_owner": "portfolio_service", "event": "PORTFOLIO_SUMMARY_EVENT", "layer": "Portfolio"},
    {"widget": "CapitalAllocationPanel", "field": "strategyAllocation", "hook": "useCapitalAllocation",
     "api": "/api/v2/portfolio/capital", "service": "portfolio_service",
     "runtime_owner": "portfolio_service", "event": "PORTFOLIO_SUMMARY_EVENT", "layer": "Portfolio"},
    {"widget": "CapitalAllocationPanel", "field": "instrumentAllocation", "hook": "useCapitalAllocation",
     "api": "/api/v2/portfolio/capital", "service": "portfolio_service",
     "runtime_owner": "portfolio_service", "event": "PORTFOLIO_SUMMARY_EVENT", "layer": "Portfolio"},
    # Workstream 7: Drawdown
    {"widget": "DrawdownPanel", "field": "currentDrawdown", "hook": "useDrawdown",
     "api": "/api/v2/portfolio/drawdown", "service": "performance_engine",
     "runtime_owner": "performance_engine", "event": "ANALYTICS_UPDATED_EVENT", "layer": "Learning"},
    {"widget": "DrawdownPanel", "field": "maximumDrawdown", "hook": "useDrawdown",
     "api": "/api/v2/portfolio/drawdown", "service": "performance_engine",
     "runtime_owner": "performance_engine", "event": "ANALYTICS_UPDATED_EVENT", "layer": "Learning"},
    {"widget": "DrawdownPanel", "field": "intradayDrawdown", "hook": "useDrawdown",
     "api": "/api/v2/portfolio/drawdown", "service": "performance_engine",
     "runtime_owner": "performance_engine", "event": "ANALYTICS_UPDATED_EVENT", "layer": "Learning"},
    {"widget": "DrawdownPanel", "field": "weeklyDrawdown", "hook": "useDrawdown",
     "api": "/api/v2/portfolio/drawdown", "service": "performance_engine",
     "runtime_owner": "performance_engine", "event": "ANALYTICS_UPDATED_EVENT", "layer": "Learning"},
    {"widget": "DrawdownPanel", "field": "recovery", "hook": "useDrawdown",
     "api": "/api/v2/portfolio/drawdown", "service": "performance_engine",
     "runtime_owner": "performance_engine", "event": "ANALYTICS_UPDATED_EVENT", "layer": "Learning"},
    {"widget": "DrawdownPanel", "field": "drawdownDuration", "hook": "useDrawdown",
     "api": "/api/v2/portfolio/drawdown", "service": "performance_engine",
     "runtime_owner": "performance_engine", "event": "ANALYTICS_UPDATED_EVENT", "layer": "Learning"},
    {"widget": "DrawdownPanel", "field": "riskLimit", "hook": "useDrawdown",
     "api": "/api/v2/portfolio/drawdown", "service": "risk_engine",
     "runtime_owner": "risk_engine", "event": "RISK_ENGINE_INVOKED", "layer": "Risk"},
    {"widget": "DrawdownPanel", "field": "currentUsage", "hook": "useDrawdown",
     "api": "/api/v2/portfolio/drawdown", "service": "risk_engine",
     "runtime_owner": "risk_engine", "event": "RISK_ENGINE_INVOKED", "layer": "Risk"},
    {"widget": "DrawdownPanel", "field": "remainingCapacity", "hook": "useDrawdown",
     "api": "/api/v2/portfolio/drawdown", "service": "risk_engine",
     "runtime_owner": "risk_engine", "event": "RISK_ENGINE_INVOKED", "layer": "Risk"},
    # Workstream 8: Performance Metrics
    {"widget": "PerformanceMetricsPanel", "field": "winRate", "hook": "usePerformanceMetrics",
     "api": "/api/v2/portfolio/performance", "service": "performance_engine",
     "runtime_owner": "performance_engine", "event": "ANALYTICS_UPDATED_EVENT", "layer": "Learning"},
    {"widget": "PerformanceMetricsPanel", "field": "profitFactor", "hook": "usePerformanceMetrics",
     "api": "/api/v2/portfolio/performance", "service": "performance_engine",
     "runtime_owner": "performance_engine", "event": "ANALYTICS_UPDATED_EVENT", "layer": "Learning"},
    {"widget": "PerformanceMetricsPanel", "field": "expectancy", "hook": "usePerformanceMetrics",
     "api": "/api/v2/portfolio/performance", "service": "performance_engine",
     "runtime_owner": "performance_engine", "event": "ANALYTICS_UPDATED_EVENT", "layer": "Learning"},
    {"widget": "PerformanceMetricsPanel", "field": "averageWin", "hook": "usePerformanceMetrics",
     "api": "/api/v2/portfolio/performance", "service": "performance_engine",
     "runtime_owner": "performance_engine", "event": "ANALYTICS_UPDATED_EVENT", "layer": "Learning"},
    {"widget": "PerformanceMetricsPanel", "field": "averageLoss", "hook": "usePerformanceMetrics",
     "api": "/api/v2/portfolio/performance", "service": "performance_engine",
     "runtime_owner": "performance_engine", "event": "ANALYTICS_UPDATED_EVENT", "layer": "Learning"},
    {"widget": "PerformanceMetricsPanel", "field": "riskReward", "hook": "usePerformanceMetrics",
     "api": "/api/v2/portfolio/performance", "service": "performance_engine",
     "runtime_owner": "performance_engine", "event": "ANALYTICS_UPDATED_EVENT", "layer": "Learning"},
    {"widget": "PerformanceMetricsPanel", "field": "sharpeRatio", "hook": "usePerformanceMetrics",
     "api": "/api/v2/portfolio/performance", "service": "performance_engine",
     "runtime_owner": "performance_engine", "event": "ANALYTICS_UPDATED_EVENT", "layer": "Learning"},
    {"widget": "PerformanceMetricsPanel", "field": "sortinoRatio", "hook": "usePerformanceMetrics",
     "api": "/api/v2/portfolio/performance", "service": "performance_engine",
     "runtime_owner": "performance_engine", "event": "ANALYTICS_UPDATED_EVENT", "layer": "Learning"},
    {"widget": "PerformanceMetricsPanel", "field": "calmarRatio", "hook": "usePerformanceMetrics",
     "api": "/api/v2/portfolio/performance", "service": "performance_engine",
     "runtime_owner": "performance_engine", "event": "ANALYTICS_UPDATED_EVENT", "layer": "Learning"},
    {"widget": "PerformanceMetricsPanel", "field": "recoveryFactor", "hook": "usePerformanceMetrics",
     "api": "/api/v2/portfolio/performance", "service": "performance_engine",
     "runtime_owner": "performance_engine", "event": "ANALYTICS_UPDATED_EVENT", "layer": "Learning"},
    # Workstream 9: Equity Curve
    {"widget": "EquityCurvePanel", "field": "points", "hook": "useEquityCurve",
     "api": "/api/v2/portfolio/equity-curve", "service": "performance_engine",
     "runtime_owner": "performance_engine", "event": "ANALYTICS_UPDATED_EVENT", "layer": "Learning"},
    {"widget": "EquityCurvePanel", "field": "equity", "hook": "useEquityCurve",
     "api": "/api/v2/portfolio/equity-curve", "service": "performance_engine",
     "runtime_owner": "performance_engine", "event": "ANALYTICS_UPDATED_EVENT", "layer": "Learning"},
    {"widget": "EquityCurvePanel", "field": "balance", "hook": "useEquityCurve",
     "api": "/api/v2/portfolio/equity-curve", "service": "performance_engine",
     "runtime_owner": "performance_engine", "event": "ANALYTICS_UPDATED_EVENT", "layer": "Learning"},
    {"widget": "EquityCurvePanel", "field": "drawdown", "hook": "useEquityCurve",
     "api": "/api/v2/portfolio/equity-curve", "service": "performance_engine",
     "runtime_owner": "performance_engine", "event": "ANALYTICS_UPDATED_EVENT", "layer": "Learning"},
    {"widget": "EquityCurvePanel", "field": "rollingReturn", "hook": "useEquityCurve",
     "api": "/api/v2/portfolio/equity-curve", "service": "performance_engine",
     "runtime_owner": "performance_engine", "event": "ANALYTICS_UPDATED_EVENT", "layer": "Learning"},
    # Workstream 10: Risk Summary
    {"widget": "RiskSummaryPanel", "field": "portfolioHeat", "hook": "usePortfolioRisk",
     "api": "/api/v2/portfolio/risk", "service": "risk_engine",
     "runtime_owner": "risk_engine", "event": "RISK_ENGINE_INVOKED", "layer": "Risk"},
    {"widget": "RiskSummaryPanel", "field": "exposure", "hook": "usePortfolioRisk",
     "api": "/api/v2/portfolio/risk", "service": "exposure_engine",
     "runtime_owner": "exposure_engine", "event": "PORTFOLIO_SUMMARY_EVENT", "layer": "Portfolio"},
    {"widget": "RiskSummaryPanel", "field": "concentrationRisk", "hook": "usePortfolioRisk",
     "api": "/api/v2/portfolio/risk", "service": "sector_risk_engine",
     "runtime_owner": "sector_risk_engine", "event": "PORTFOLIO_SUMMARY_EVENT", "layer": "Portfolio"},
    {"widget": "RiskSummaryPanel", "field": "netDelta", "hook": "usePortfolioRisk",
     "api": "/api/v2/portfolio/risk", "service": "risk_engine",
     "runtime_owner": "risk_engine", "event": "RISK_ENGINE_INVOKED", "layer": "Risk"},
    {"widget": "RiskSummaryPanel", "field": "netGamma", "hook": "usePortfolioRisk",
     "api": "/api/v2/portfolio/risk", "service": "risk_engine",
     "runtime_owner": "risk_engine", "event": "RISK_ENGINE_INVOKED", "layer": "Risk"},
    {"widget": "RiskSummaryPanel", "field": "netTheta", "hook": "usePortfolioRisk",
     "api": "/api/v2/portfolio/risk", "service": "risk_engine",
     "runtime_owner": "risk_engine", "event": "RISK_ENGINE_INVOKED", "layer": "Risk"},
    {"widget": "RiskSummaryPanel", "field": "netVega", "hook": "usePortfolioRisk",
     "api": "/api/v2/portfolio/risk", "service": "risk_engine",
     "runtime_owner": "risk_engine", "event": "RISK_ENGINE_INVOKED", "layer": "Risk"},
    {"widget": "RiskSummaryPanel", "field": "correlation", "hook": "usePortfolioRisk",
     "api": "/api/v2/portfolio/risk", "service": "correlation_engine",
     "runtime_owner": "correlation_engine", "event": "PORTFOLIO_SUMMARY_EVENT", "layer": "Portfolio"},
    {"widget": "RiskSummaryPanel", "field": "diversification", "hook": "usePortfolioRisk",
     "api": "/api/v2/portfolio/risk", "service": "portfolio_manager",
     "runtime_owner": "portfolio_manager", "event": "PORTFOLIO_SUMMARY_EVENT", "layer": "Portfolio"},
    # Workstream 11: AI Portfolio Insights
    {"widget": "PortfolioAIInsightsPanel", "field": "bias", "hook": "usePortfolioInsights",
     "api": "/api/v2/portfolio/insights", "service": "portfolio_service",
     "runtime_owner": "portfolio_service", "event": "PORTFOLIO_UPDATED_EVENT", "layer": "Portfolio"},
    {"widget": "PortfolioAIInsightsPanel", "field": "summary", "hook": "usePortfolioInsights",
     "api": "/api/v2/portfolio/insights", "service": "portfolio_service",
     "runtime_owner": "portfolio_service", "event": "PORTFOLIO_UPDATED_EVENT", "layer": "Portfolio"},
    {"widget": "PortfolioAIInsightsPanel", "field": "recommendation", "hook": "usePortfolioInsights",
     "api": "/api/v2/portfolio/insights", "service": "portfolio_service",
     "runtime_owner": "portfolio_service", "event": "PORTFOLIO_UPDATED_EVENT", "layer": "Portfolio"},
    {"widget": "PortfolioAIInsightsPanel", "field": "confidence", "hook": "usePortfolioInsights",
     "api": "/api/v2/portfolio/insights", "service": "portfolio_service",
     "runtime_owner": "portfolio_service", "event": "PORTFOLIO_UPDATED_EVENT", "layer": "Portfolio"},
    {"widget": "PortfolioAIInsightsPanel", "field": "factors", "hook": "usePortfolioInsights",
     "api": "/api/v2/portfolio/insights", "service": "portfolio_service",
     "runtime_owner": "portfolio_service", "event": "PORTFOLIO_UPDATED_EVENT", "layer": "Portfolio"},
    # Winning Edge
    {"widget": "WinningEdgePanel", "field": "winRate", "hook": "useAnalytics",
    "api": "/api/v1/dashboard/analytics", "service": "analytics_manager",
    "runtime_owner": "analytics_manager", "event": "TRADE_RECORDED", "layer": "Learning"},
    # Execution Status
    {"widget": "ExecutionStatus", "field": "broker", "hook": "useBrokerStatus",
    "api": "/api/v1/broker/connection-status", "service": "broker_status_service",
    "runtime_owner": "broker_status_service", "event": None, "layer": "Execution"},
    # AI Reasoning
    {"widget": "AIReasoning", "field": "currentStrategy", "hook": "useAIReasoning",
    "api": "Derived", "service": "current_decision_service",
    "runtime_owner": "current_decision_service", "event": "SIGNAL_GENERATED_EVENT", "layer": "Brain / Signal"},
    # System Health
    {"widget": "SystemHealthRibbon", "field": "health", "hook": "useSystemHealthRibbon",
    "api": "Multiple", "service": "service_monitor",
    "runtime_owner": "service_monitor", "event": None, "layer": "Runtime Orchestration"},
]
