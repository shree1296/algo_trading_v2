"""DashboardHeaderService — single source for /dashboard/header data.

Encapsulates all data sources needed by the dashboard header:

  - MarketStatusService  →  NIFTY / BANKNIFTY / SENSEX / FINNIFTY / MIDCPNIFTY / BANKEX / feed_status
  - ExecutionManager     →  capital / margin / daily PnL / broker status
  - AnalyticsManager     →  win rate / PnL analytics (for potential future header use)

The router only calls:
    service.get_dashboard_header()
"""

from __future__ import annotations
from backend_v2.broker.indstocks_resolver import get_indstocks_broker

import logging
import os
import time
from datetime import datetime, timezone
from typing import Any

from backend_v2.api.dashboard_utils import fmt_clock
from backend_v2.core.dependencies import get_model_version_manager
from backend_v2.core.latency_utils import elapsed_ms, compute_feed_age_ms
from backend_v2.core.market_calendar import MarketCalendar
from backend_v2.layer1_market.market_status_service import market_status_service
from backend_v2.layer1_market.market_state import get_latency_stats
from backend_v2.services.broker_status_service import broker_status_service
from backend_v2.services.dashboard_status_builder import dashboard_status_builder

logger = logging.getLogger(__name__)

# Single instance: avoids reloading calendar/session rules per-request
_market_calendar = MarketCalendar()


def _normalize_timestamp(value: Any) -> Optional[str]:
    """Normalize epoch-style timestamps to ISO strings for API responses."""
    if value in (None, ""):
        return None

    if isinstance(value, str):
        text = value.strip()
        if not text:
            return None
        try:
            return datetime.fromtimestamp(float(text), timezone.utc).isoformat().replace("+00:00", "Z")
        except (TypeError, ValueError):
            return text

    if isinstance(value, (int, float)) and not isinstance(value, bool):
        try:
            return datetime.fromtimestamp(float(value), timezone.utc).isoformat().replace("+00:00", "Z")
        except (TypeError, ValueError):
            return str(value)

    return str(value)


def _first_number(*values: Any) -> Optional[float]:
    """Return the first numeric value from a broker payload field list."""
    for value in values:
        if value in (None, ""):
            continue
        try:
            return float(value)
        except (TypeError, ValueError):
            continue
    return None


def _account_values_from_margins(
    margins: Any,
) -> tuple[Optional[float], Optional[float]]:
    """
    Extract account values from Zerodha margins.

    capital           -> Total account equity
    available_margin  -> Funds currently available for trading
    """

    if not isinstance(margins, dict):
        return None, None

    equity = margins.get("equity", {})
    if not isinstance(equity, dict):
        return None, None

    available = equity.get("available", {})
    if not isinstance(available, dict):
        available = {}

    capital = _first_number(
        equity.get("net"),
    )

    available_margin = _first_number(
        available.get("live_balance"),
        available.get("cash"),
    )

    return capital, available_margin


class DashboardHeaderService:
    """Orchestrate market status + broker account data for the header endpoint.

    The router injection provides the ExecutionManager; we internally
    use the global market_status_service for index quotes.
    """

    def __init__(self) -> None:
        self._started = False

    # ── Lifecycle ───────────────────────────────────────────────

    def start(self) -> None:
        """Start the service (reserved for future EventBus subscriptions)."""
        if self._started:
            return
        self._started = True
        logger.info("✅ DashboardHeaderService started")

    def stop(self) -> None:
        """Stop the service."""
        self._started = False
        logger.info("✅ DashboardHeaderService stopped")

    # ── Public API ──────────────────────────────────────────────

    def get_dashboard_header(
        self,
        execution_manager: Any,
    ) -> dict[str, Any]:
        """Assemble the /dashboard/header response payload.

        Orchestrates three data sources:
          1. MarketStatusService  → market prices, feed health
          2. ExecutionManager     → broker account, PnL
          3. Version info         → AI version string (fallback)

        Contract (stable):
          - capital, dailyPnL, availableMargin may be null.
          - feed_status indicates source freshness.
          - data_status tracks field-level health.
        """
        start_time = time.perf_counter()
        now = datetime.now(timezone.utc)

        # ── Market status via hybrid service ────────────────────
        status = market_status_service.get_market_status()

        # Extract all index values (flat keys from market_status_service)
        nifty_value: Optional[float] = status.get("nifty")
        bank_value: Optional[float] = status.get("banknifty")
        sensex_value: Optional[float] = status.get("sensex")
        finnifty_value: Optional[float] = status.get("finnifty")
        midcpnifty_value: Optional[float] = status.get("midcpnifty")
        bankex_value: Optional[float] = status.get("bankex")

        feed_status: str = status.get("feed_status", "OFFLINE")
        data_source: str = status.get("data_source", "none")
        quote_timestamp: Optional[str] = _normalize_timestamp(status.get("quote_timestamp"))

        # ── Market open/closed label ────────────────────────────
        feed_status_val: str = status.get("feed_status", "OFFLINE")
        market_open: bool = bool(status.get("market_open", False))

        if not market_open:
            market_status = "CLOSED"
        elif feed_status_val == "LIVE":
            market_status = "LIVE"
        elif feed_status_val == "STALE":
            market_status = "DEGRADED"
        else:
            # Fallback: calendar says open, but feed status is unknown.
            # Treat as DEGRADED rather than assuming LIVE.
            market_status = "DEGRADED"

        # ── Broker status via BrokerStatusService (single source of truth) ──
        broker_status: Optional[str] = broker_status_service.get_status()

        # ── Account summary via ExecutionManager ────────────────
        capital: Any = None
        available_margin: Any = None
        daily_pnl: Any = None
        try:
            if execution_manager is not None and hasattr(execution_manager, "get_margins"):
                margins = execution_manager.get_margins() or {}
                capital, available_margin = _account_values_from_margins(margins)
        except Exception:
            logger.exception("DashboardHeaderService: Zerodha margins failed")

        try:
            if execution_manager is not None and hasattr(execution_manager, "get_account_summary"):
                summary = execution_manager.get_account_summary() or {}
                capital = capital if capital is not None else summary.get("capital")
                available_margin = (
                    available_margin
                    if available_margin is not None
                    else summary.get("availableMargin")
                )
                daily_pnl = summary.get("dailyPnL")
        except Exception:
            logger.exception("DashboardHeaderService: account summary failed")

        # ── AI version ──────────────────────────────────────────
        ai_version: Optional[str] = None
        try:
            from backend_v2.VERSION_INFO import AI_VERSION  # type: ignore
            ai_version = AI_VERSION
        except Exception:
            try:
                version_manager = get_model_version_manager()
                active = version_manager.get_active_version()
                ai_version = str(active.get("version")) if active else None
            except Exception:
                ai_version = os.getenv("APP_VERSION") or None

        latency_ms = elapsed_ms(start_time)

        # ── Pipeline latency breakdown from Layer 1 ─────────────
        broker_latency_avg_ms: Optional[float] = None
        broker_latency_max_ms: Optional[float] = None
        processing_latency_avg_ms: Optional[float] = None
        processing_latency_max_ms: Optional[float] = None
        latency_samples: int = 0
        try:
            stats = get_latency_stats()
            broker_latency_avg_ms = (
                round(stats.get("broker_latency_avg", 0.0) * 1000, 1)
                if stats.get("samples", 0) > 0 else None
            )
            broker_latency_max_ms = (
                round(stats.get("broker_latency_max", 0.0) * 1000, 1)
                if stats.get("samples", 0) > 0 else None
            )
            processing_latency_avg_ms = (
                round(stats.get("processing_latency_avg", 0.0) * 1000, 2)
                if stats.get("samples", 0) > 0 else None
            )
            processing_latency_max_ms = (
                round(stats.get("processing_latency_max", 0.0) * 1000, 2)
                if stats.get("samples", 0) > 0 else None
            )
            latency_samples = stats.get("samples", 0)
        except Exception:
            logger.exception("DashboardHeaderService: failed to get latency stats")

        # ── Feed age (how stale is the last quote) ─────────────
        feed_age_ms = compute_feed_age_ms(quote_timestamp, now)

        # ── Data status via builder ─────────────────────────
        data_status = (
            dashboard_status_builder
            .add("capital", capital)
            .add("dailyPnL", daily_pnl)
            .add("availableMargin", available_margin)
            .add("nifty", nifty_value)
            .add("bankNifty", bank_value)
            .add("sensex", sensex_value)
            .add("finnifty", finnifty_value)
            .add("midcpnifty", midcpnifty_value)
            .add("bankex", bankex_value)
            .add("latencyMs", latency_ms, ok_predicate=lambda v: isinstance(v, (int, float)))
            .add("aiVersion", ai_version, ok_predicate=lambda v: bool(v))
            .build(data_source=data_source, feed_status=feed_status)
        )

        return {
            "capital": capital,
            "dailyPnL": daily_pnl,
            "availableMargin": available_margin,
            "marketStatus": market_status,
            "nifty": nifty_value,
            "bankNifty": bank_value,
            "sensex": sensex_value,
            "finnifty": finnifty_value,
            "midcpnifty": midcpnifty_value,
            "bankex": bankex_value,
            "aiVersion": ai_version,
            "brokerStatus": broker_status,
            "latencyMs": latency_ms,
            "currentTime": fmt_clock(now),
            # Hybrid data source metadata
            "feed_status": feed_status,
            "data_source": data_source,
            "quote_timestamp": quote_timestamp,
            "market_open": market_open,
            "data_status": data_status,
            # Pipeline observability
            "pipeline": {
                "dashboard_service_ms": latency_ms,
                "feed": {
                    "status": feed_status,
                    "source": data_source,
                    "age_ms": feed_age_ms,
                    "timestamp": quote_timestamp,
                },
                "broker": {
                    "avg_latency_ms": broker_latency_avg_ms,
                    "max_latency_ms": broker_latency_max_ms,
                },
                "processing": {
                    "avg_latency_ms": processing_latency_avg_ms,
                    "max_latency_ms": processing_latency_max_ms,
                },
                "samples": latency_samples,
            },
        }


# Global singleton — matches existing service pattern
# (e.g. market_status_service, current_decision_service, bot_log_service)
dashboard_header_service = DashboardHeaderService()