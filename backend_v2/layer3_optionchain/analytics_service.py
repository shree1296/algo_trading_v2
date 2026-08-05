from __future__ import annotations

from typing import Any

from backend_v2.core.event_bus import EventBus, event_bus
from backend_v2.core.underlying_registry import UnderlyingRegistry
from backend_v2.layer1_market.market_state import LIVE_QUOTES, MARKET_STATE_LOCK, LAST_KNOWN_QUOTES, LAST_KNOWN_OPTION_CONTRACT_QUOTES
from backend_v2.layer1_market.option_chain_service import OptionChainService
from backend_v2.layer3_optionchain.chain_builder import ChainBuilder
from backend_v2.layer3_optionchain.chain_validator import ChainValidator
from backend_v2.layer3_optionchain.expiry_manager import ExpiryManager
from backend_v2.layer3_optionchain.greeks_engine import GreeksEngine
from backend_v2.layer3_optionchain.iv_engine import IvEngine
from backend_v2.layer3_optionchain.max_pain_engine import MaxPainEngine
from backend_v2.layer3_optionchain.oi_buildup_engine import OiBuildupEngine
from backend_v2.layer3_optionchain.option_chain_snapshot_service import option_chain_snapshot_service
from backend_v2.layer3_optionchain.pcr_engine import PcrEngine
from backend_v2.layer3_optionchain.strike_selector import StrikeSelector


import time
import logging

logger = logging.getLogger(__name__)


class AnalyticsService:
    """Event-driven option-chain analytics service for Layer 3.

    Maintains per-symbol caches: option_chain_cache[symbol] and
    chain_analytics_cache[symbol].  Do NOT add a `latest_snapshot`
    field -- it can only hold one symbol at a time and silently
    loses the data for the other index.

    All symbol normalisation and metadata lookups are delegated to
    UnderlyingRegistry.  The service never hardcodes index names.
    """

    def __init__(self, bus: EventBus | None = None) -> None:
        self.bus = bus or event_bus
        self.chain_builder = ChainBuilder()
        self.validator = ChainValidator()
        self.expiry_manager = ExpiryManager()
        self.strike_selector = StrikeSelector()
        self.pcr_engine = PcrEngine()
        self.max_pain_engine = MaxPainEngine()
        self.oi_buildup_engine = OiBuildupEngine()
        self.iv_engine = IvEngine()
        self.greeks_engine = GreeksEngine()
        self.option_chain_cache: dict[str, dict[str, Any]] = {}
        self.chain_analytics_cache: dict[str, dict[str, Any]] = {}
        self.expiry_cache: dict[str, list[str]] = {}
        # Throttle: rebuild chain at most once per second per symbol
        self._last_rebuild_time: dict[str, float] = {}
        self._rebuild_min_interval: float = 1.0  # seconds

    def _build_chain_from_live_quotes(self, symbol: str, expiry: str | None = None) -> list[dict[str, Any]]:
        """Build option chain from live quotes in LIVE_QUOTES cache.

        Uses LAST_KNOWN_OPTION_CONTRACT_QUOTES as fallback for strikes that have
        no live data (e.g. market closed, WebSocket disconnected, stale cleanup).
        Also persists any non-zero live data to LAST_KNOWN_OPTION_CONTRACT_QUOTES
        so it survives stale cleanup.
        """
        try:
            # Get the base chain structure with tokens and trading symbols
            chain_base = OptionChainService._get_chain_base(symbol, expiry)
            base_data = chain_base.get("data", [])
            actual_expiry = chain_base.get("expiry", expiry)

            chain = []
            with MARKET_STATE_LOCK:
                for strike_info in base_data:
                    ce_symbol = strike_info.get("ce_symbol")
                    pe_symbol = strike_info.get("pe_symbol")
                    ce_token = strike_info.get("ce_token")
                    pe_token = strike_info.get("pe_token")

                    # Look up current quotes from LIVE_QUOTES using trading symbols (not tokens)
                    # market_feed stores data under trading symbol keys like "NIFTY2670723850CE"
                    ce_quote = LIVE_QUOTES.get(ce_symbol, {}) if ce_symbol else {}
                    pe_quote = LIVE_QUOTES.get(pe_symbol, {}) if pe_symbol else {}

                    # If symbol-based lookup failed, fall back to token-based lookup.
                    # This handles cases where the trading symbol key doesn't match
                    # the LIVE_QUOTES key due to TOKEN_SYMBOL_MAP mismatches.
                    if (not ce_quote or ce_quote == {}) and ce_token is not None:
                        ce_quote = LIVE_QUOTES.get(int(ce_token), {})
                    if (not pe_quote or pe_quote == {}) and pe_token is not None:
                        pe_quote = LIVE_QUOTES.get(int(pe_token), {})

                    # If LIVE_QUOTES has no data for this strike, fall back to
                    # LAST_KNOWN_OPTION_CONTRACT_QUOTES. This ensures that even when
                    # the market is closed or WebSocket drops, we still serve the last
                    # known LTP / OI instead of zeros.
                    if (not ce_quote or ce_quote == {}) and ce_symbol and ce_symbol in LAST_KNOWN_OPTION_CONTRACT_QUOTES:
                        ce_quote = LAST_KNOWN_OPTION_CONTRACT_QUOTES[ce_symbol]
                    if (not pe_quote or pe_quote == {}) and pe_symbol and pe_symbol in LAST_KNOWN_OPTION_CONTRACT_QUOTES:
                        pe_quote = LAST_KNOWN_OPTION_CONTRACT_QUOTES[pe_symbol]

                    # Get the LTP values (may still be 0 if no live or last-known data)
                    ce_ltp = ce_quote.get("ltp", 0.0) or 0.0
                    pe_ltp = pe_quote.get("ltp", 0.0) or 0.0

                    # Persist non-zero option contract data to LAST_KNOWN_OPTION_CONTRACT_QUOTES
                    # so it survives cleanup_stale_quotes() and market close.
                    if ce_symbol and float(ce_ltp) > 0:
                        LAST_KNOWN_OPTION_CONTRACT_QUOTES[ce_symbol] = dict(ce_quote)
                        LAST_KNOWN_OPTION_CONTRACT_QUOTES[ce_symbol]["_last_known_timestamp"] = time.time()
                    if pe_symbol and float(pe_ltp) > 0:
                        LAST_KNOWN_OPTION_CONTRACT_QUOTES[pe_symbol] = dict(pe_quote)
                        LAST_KNOWN_OPTION_CONTRACT_QUOTES[pe_symbol]["_last_known_timestamp"] = time.time()

                    row = {
                        "strike": strike_info.get("strike", 0),
                        "expiry": actual_expiry,
                        "ce_token": ce_token,
                        "pe_token": pe_token,
                        "ce_ltp": ce_ltp,
                        "ce_oi": ce_quote.get("oi", 0) or 0,
                        "ce_volume": ce_quote.get("volume", 0) or 0,
                        "ce_change_oi": ce_quote.get("change_oi", 0) or 0,
                        "pe_ltp": pe_ltp,
                        "pe_oi": pe_quote.get("oi", 0) or 0,
                        "pe_volume": pe_quote.get("volume", 0) or 0,
                        "pe_change_oi": pe_quote.get("change_oi", 0) or 0,
                    }
                    chain.append(row)

            return chain
        except Exception as e:
            # Fallback to empty chain if any error
            return []

    @staticmethod
    def _has_non_zero_ltp(chain: list[dict[str, Any]]) -> bool:
        """Check if any row in the chain has non-zero CE or PE LTP."""
        for row in chain:
            try:
                if float(row.get("ce_ltp", 0) or 0) > 0 or float(row.get("pe_ltp", 0) or 0) > 0:
                    return True
            except (TypeError, ValueError):
                continue
        return False

    def refresh_symbol(self, symbol: str, spot: float | None = None, chain: list[dict[str, Any]] | None = None, expiry: str | None = None) -> bool:
        """Single-source-of-truth for option chain rebuild.

        Builds the chain (if not provided), validates non-zero LTP,
        builds the snapshot, updates all caches (per-symbol, no
        latest_snapshot), persists to disk, and publishes
        OPTION_CHAIN_UPDATED_EVENT.

        Records rebuild timestamp so the throttle in handle_tick
        applies even when called directly (e.g. from scheduler).

        Disk persistence is best-effort and isolated -- a disk failure
        never blocks the live pipeline (cache update + event publish).

        Args:
            symbol: Canonical index symbol (e.g. NIFTY, BANKNIFTY, FINNIFTY, etc.).
            spot: Current spot price. If None, resolved from LIVE_QUOTES.
            chain: Pre-built chain list. If None, built from live quotes.
            expiry: Target expiry date string.

        Returns:
            True if the cache was updated, False if skipped (no data).
        """
        now = time.time()

        # Resolve spot if not provided
        if spot is None:
            with MARKET_STATE_LOCK:
                # Use registry to get the correct lookup keys for this symbol.
                live_keys = UnderlyingRegistry.get_live_quote_keys(symbol)
                index_quote = {}
                for key in live_keys:
                    index_quote = LIVE_QUOTES.get(key, {})
                    if index_quote and isinstance(index_quote, dict) and (index_quote.get("ltp") or index_quote.get("last_price")):
                        break
                if not index_quote or not isinstance(index_quote, dict):
                    index_quote = LAST_KNOWN_QUOTES.get(symbol, {})
            spot = index_quote.get("ltp")

        if spot is None:
            return False

        # Build chain from live quotes if not provided
        if not chain:
            chain = self._build_chain_from_live_quotes(symbol, expiry)

        # CRITICAL: Do NOT overwrite cache with all-zero data
        if not self._has_non_zero_ltp(chain) and symbol in self.option_chain_cache:
            self.option_chain_cache[symbol]["spot"] = float(spot)
            return False

        snapshot = self.chain_builder.build_snapshot(symbol, chain, float(spot), expiry)
        self.option_chain_cache[symbol] = snapshot
        self.chain_analytics_cache[symbol] = {
            "pcr": snapshot.get("pcr"),
            "max_pain": snapshot.get("max_pain"),
            "flow_bias": snapshot.get("flow_bias"),
            "expiry_state": snapshot.get("expiry_state"),
            "chain_quality": snapshot.get("chain_quality", {}),
        }
        self.expiry_cache[symbol] = self.expiry_manager.get_available_expiries(symbol)

        # Record rebuild time for throttle bookkeeping.
        self._last_rebuild_time[symbol] = now

        # Persist to disk (best-effort).  Isolated in try/except so that
        # a disk failure never blocks the live pipeline -- the market
        # should never stop because disk I/O failed.
        try:
            option_chain_snapshot_service.save(symbol, snapshot)
        except Exception:
            logger.exception(
                "Disk persistence failed for symbol=%s -- live pipeline continues",
                symbol,
            )

        # Publish event -- always runs, regardless of disk outcome.
        self.bus.publish_sync("OPTION_CHAIN_UPDATED_EVENT", snapshot)
        return True

    def handle_tick(self, payload: dict[str, Any] | None = None, **kwargs) -> None:
        if payload is None:
            payload = {}
        # Merge kwargs into payload for backward compatibility
        merged = {**payload, **kwargs}

        # ── Change 1: No default to NIFTY ──────────────────────────
        raw_symbol = merged.get("symbol")
        if not raw_symbol:
            return
        symbol = str(raw_symbol)

        # ── Change 2: Single registry lookup ───────────────────────
        symbol = UnderlyingRegistry.normalize_symbol(symbol)
        if symbol is None:
            return  # not a known underlying

        metadata = UnderlyingRegistry.get_metadata(symbol)
        if metadata is None:
            return  # should not happen, but defensive

        # Ignore option contract ticks; rebuild only for underlying indices.
        # The registry's metadata confirms this is a supported underlying.

        # Throttle: only rebuild option chain once per second per symbol.
        now = time.time()
        last_rebuild = self._last_rebuild_time.get(symbol, 0.0)
        if now - last_rebuild < self._rebuild_min_interval:
            # Only update spot in cache for quick API reads, skip full chain rebuild
            spot = merged.get("ltp") or merged.get("spot")
            if spot is not None and symbol in self.option_chain_cache:
                self.option_chain_cache[symbol]["spot"] = float(spot)
            return

        try:
            # Get spot: try tick payload first, then LIVE_QUOTES (multi-key), then LAST_KNOWN_QUOTES
            spot = merged.get("ltp") or merged.get("spot")
            if not spot:
                with MARKET_STATE_LOCK:
                    live_keys = UnderlyingRegistry.get_live_quote_keys(symbol)
                    index_quote = {}
                    for key in live_keys:
                        index_quote = LIVE_QUOTES.get(key, {})
                        if index_quote and isinstance(index_quote, dict) and (index_quote.get("ltp") or index_quote.get("last_price")):
                            break
                    if not index_quote or not isinstance(index_quote, dict):
                        index_quote = LAST_KNOWN_QUOTES.get(symbol, {})
                spot = index_quote.get("ltp")
            chain = merged.get("chain") or []
            expiry = merged.get("expiry")

            # If spot is still None after fallbacks, skip rebuild (no data available yet)
            if spot is None:
                return

            # Delegate to refresh_symbol for the unified rebuild pipeline.
            self.refresh_symbol(symbol, spot=spot, chain=chain, expiry=expiry)
        except Exception:
            logger.exception(
                "handle_tick failed for symbol=%s - chain_builder or _build_chain raised",
                symbol,
            )

    def get_analytics(self, symbol: str) -> dict[str, Any] | None:
        return self.chain_analytics_cache.get(symbol)

    def get_dashboard_summary(self, symbol: str) -> dict[str, Any] | None:
        """Return a lightweight analytics summary suitable for the dashboard market endpoint.

        Abstracts cache internals so the router never reads from option_chain_cache
        or chain_analytics_cache directly.

        Returns a dict with:
          - pcr: float | None
          - sentiment: str (from flow_bias, defaults to "NEUTRAL")
          - regime: str (from expiry_state, defaults to "STABLE")
          - max_pain: float | None
          - atm: float | None
          - spot: float | None
          - expiry: str | None

        Returns None if no cache data exists for the given symbol.
        """
        snapshot = self.option_chain_cache.get(symbol)
        analytics = self.chain_analytics_cache.get(symbol)

        if not snapshot and not analytics:
            return None

        return {
            "pcr": analytics.get("pcr") if analytics else None,
            "sentiment": (analytics.get("flow_bias") or "NEUTRAL") if analytics else "NEUTRAL",
            "regime": (analytics.get("expiry_state") or "STABLE") if analytics else "STABLE",
            "max_pain": snapshot.get("max_pain") if snapshot else None,
            "atm": snapshot.get("atm") if snapshot else None,
            "spot": snapshot.get("spot") if snapshot else None,
            "expiry": snapshot.get("expiry") if snapshot else None,
        }

    def get_dashboard_analytics(self) -> dict[str, Any]:
        """
        Returns analytics payload expected by
        GET /api/v1/dashboard/analytics.

        This endpoint powers dashboard analytics widgets.

        Trading performance metrics are currently unavailable because
        they belong to the execution/performance subsystem, not Layer 3.

        Layer 3 only provides option-chain analytics.
        """
        analytics = {}

        # Iterate ALL supported underlyings via the registry.
        for symbol in UnderlyingRegistry.get_supported_underlyings():
            summary = self.get_dashboard_summary(symbol)
            if summary is not None:
                analytics[symbol] = summary

        return {
            # ── All trading metrics are intentionally None ──
            # These are NOT zero. Zero is a valid production value.
            # None tells the frontend "data does not yet exist".
            "netPnL": None,
            "winRate": None,
            "avgWin": None,
            "avgLoss": None,
            "sharpe": None,
            "drawdown": None,
            "equityCurve": None,
            "winningTrades": None,

            # Layer 3 analytics (real data when available)
            "analytics": analytics,

            # Per-field availability status
            "availability": {
                "netPnL": {"status": "unavailable", "reason": "Execution analytics belong to the portfolio/execution subsystem, not Layer 3 option-chain analytics", "owner": "PortfolioManager / ExecutionManager"},
                "winRate": {"status": "unavailable", "reason": "Execution analytics belong to the portfolio/execution subsystem, not Layer 3 option-chain analytics", "owner": "PortfolioManager / ExecutionManager"},
                "avgWin": {"status": "unavailable", "reason": "Execution analytics belong to the portfolio/execution subsystem, not Layer 3 option-chain analytics", "owner": "PortfolioManager / ExecutionManager"},
                "avgLoss": {"status": "unavailable", "reason": "Execution analytics belong to the portfolio/execution subsystem, not Layer 3 option-chain analytics", "owner": "PortfolioManager / ExecutionManager"},
                "sharpe": {"status": "unavailable", "reason": "Execution analytics belong to the portfolio/execution subsystem, not Layer 3 option-chain analytics", "owner": "PortfolioManager / ExecutionManager"},
                "drawdown": {"status": "unavailable", "reason": "Execution analytics belong to the portfolio/execution subsystem, not Layer 3 option-chain analytics", "owner": "PortfolioManager / ExecutionManager"},
                "equityCurve": {"status": "unavailable", "reason": "Execution analytics belong to the portfolio/execution subsystem, not Layer 3 option-chain analytics", "owner": "PortfolioManager / ExecutionManager"},
                "winningTrades": {"status": "unavailable", "reason": "Execution analytics belong to the portfolio/execution subsystem, not Layer 3 option-chain analytics", "owner": "PortfolioManager / ExecutionManager"},
            },
        }
