from __future__ import annotations

import logging
from typing import Any

from backend_v2.core.event_bus import event_bus
from backend_v2.layer3_optionchain.analytics_service import AnalyticsService
from backend_v2.layer3_optionchain.intraday_runtime import IntradayAnalyticsRuntime
from backend_v2.layer3_optionchain.insights_runtime import InsightsRuntime

logger = logging.getLogger(__name__)


class OptionChainManager:
    """High-level coordinator for option-chain intelligence services."""

    def __init__(self, analytics_service: AnalyticsService | None = None) -> None:
        self.analytics_service = analytics_service or AnalyticsService(event_bus)
        self.event_bus = event_bus
        self.intraday_runtime = IntradayAnalyticsRuntime(event_bus)
        self.insights_runtime = InsightsRuntime(event_bus)

    def initialize(self) -> None:
        self.event_bus.subscribe("TICK_UPDATE_EVENT", self.handle_tick)
        self.intraday_runtime.initialize()
        self.insights_runtime.initialize()

    def handle_tick(self, payload: dict[str, Any] | None = None, **kwargs) -> None:
        self.analytics_service.handle_tick(payload, **kwargs)

    def get_latest_snapshot(self) -> dict[str, Any] | None:
        """⚠️ Deprecated — returns None since latest_snapshot was removed.
        Use analytics_service.option_chain_cache[symbol] or
        chain_analytics_cache[symbol] for per-symbol data."""
        return None

    def compute_analytics(self, symbol: str) -> dict[str, Any]:
        if self.analytics_service is None:
            return {"symbol": symbol}
        analytics = self.analytics_service.get_analytics(symbol)
        if analytics is not None:
            return analytics
        return {"symbol": symbol}

    def refresh(self) -> None:
        """Refresh option chain by triggering analytics re-computation.
        Called by SchedulerRuntime during prediction cycles.

        Delegates to AnalyticsService.refresh_symbol() which is the
        single-source-of-truth for option chain rebuild. Prevents
        duplicated logic between refresh() and handle_tick().
        """
        if not self.analytics_service:
            return
        for symbol in ["NIFTY", "BANKNIFTY"]:
            try:
                self.analytics_service.refresh_symbol(symbol)
            except Exception:
                logger.exception("Option-chain refresh failed for %s", symbol)

    def snapshot(self) -> dict[str, Any] | None:
        """Return a merged snapshot across both NIFTY and BANKNIFTY.

        Called by SchedulerRuntime during market snapshot phase.
        Returns per-symbol data from the analytics caches instead of
        relying on a single `latest_snapshot` field.
        """
        nifty = self.analytics_service.option_chain_cache.get("NIFTY", {})
        banknifty = self.analytics_service.option_chain_cache.get("BANKNIFTY", {})
        if not nifty and not banknifty:
            return None
        return {
            "NIFTY": nifty,
            "BANKNIFTY": banknifty,
            "NIFTY_analytics": self.analytics_service.get_analytics("NIFTY"),
            "BANKNIFTY_analytics": self.analytics_service.get_analytics("BANKNIFTY"),
        }
