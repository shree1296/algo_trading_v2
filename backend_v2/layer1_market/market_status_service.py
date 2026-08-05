"""Market status service — hybrid data source for dashboard.

Provides the dashboard with the best available market data using a
strict priority chain:

  1. LIVE_QUOTES  — WebSocket tick data (real-time, market open)
  2. REST Quote   — KiteConnect REST API ltp() call (fresh, market closed)
  3. Snapshot     — Last persisted snapshot from MarketSnapshotService
  4. None         — No data available

The service explicitly tracks the *source* of each data point so the
frontend can display appropriate status indicators.
"""

from __future__ import annotations

import logging
import time
from datetime import datetime, timezone
from typing import Any

from backend_v2.core.market_calendar import MarketCalendar
from backend_v2.layer1_market.market_state import (
    INDEX_TOKENS,
    SYMBOL_TO_TOKEN,
    LIVE_QUOTES,
    LAST_KNOWN_QUOTES,
    MARKET_STATE_LOCK,
)

logger = logging.getLogger(__name__)

# Index token → symbol mapping from canonical source
_INDEX_TOKENS = dict(INDEX_TOKENS)
_SYMBOL_TO_TOKEN = dict(SYMBOL_TO_TOKEN)

# Stable ordering by token (not alphabetically)
_INDEX_SYMBOLS = sorted(
    _SYMBOL_TO_TOKEN.keys(),
    key=lambda s: _SYMBOL_TO_TOKEN[s]
)

# ── Stable list of dashboard index field names ──────────────────
# Consumers should use this instead of hardcoding NIFTY/BANKNIFTY.
INDEX_FIELDS = tuple(symbol.lower() for symbol in _INDEX_SYMBOLS)


class MarketStatusService:
    """Hybrid data source for dashboard market status.

    Priority chain: LIVE_QUOTES → REST Quote → Snapshot → None.
    """

    def __init__(self, market_calendar: MarketCalendar | None = None) -> None:
        self._calendar = market_calendar or MarketCalendar()
        self._snapshot_service: Any = None  # Lazy-injected
        self._kite_client: Any = None  # Injected authenticated client
        self._last_rest_refresh: float = 0.0
        self._rest_cache: dict[str, Any] | None = None
        self._rest_cache_ttl: float = 30.0  # seconds

    # ── Injection ───────────────────────────────────────────────

    def set_snapshot_service(self, service: Any) -> None:
        """Inject the MarketSnapshotService instance (set during bootstrap)."""
        self._snapshot_service = service

    def initialize(self, kite_client: Any = None, snapshot_service: Any = None) -> None:
        """Initialize with the authenticated broker client from lifecycle.

        Uses the already-authenticated Kite client from the lifecycle's
        market_feed instead of creating a separate client instance.
        """
        if kite_client is not None:
            self._kite_client = kite_client
        if snapshot_service is not None:
            self._snapshot_service = snapshot_service

    # ── Constants ──────────────────────────────────────────────

    TICK_STALE_THRESHOLD_SECONDS: float = 90.0

    # ── Public API ──────────────────────────────────────────────

    def get_index_fields(self) -> tuple[str, ...]:
        """
        Return all dashboard index fields.

        Single source of truth for every dashboard/API.
        """
        return INDEX_FIELDS

    def get_market_status(self) -> dict[str, Any]:
        """Return the best available market data with source metadata.

        Uses calendar + tick-freshness cross-check to determine true
        market status. The calendar says when trading *should* be
        happening; tick freshness confirms whether it *actually* is.
        This catches unscheduled holidays / muhurat-timing exceptions
        that a static holiday list might miss.

        Returns a DTO with:
          - market_open: bool
          - feed_status: "LIVE" | "REST" | "STALE" | "SNAPSHOT" | "OFFLINE"
          - data_source: "live" | "live_cache" | "rest" | "snapshot" | "none"
          - quote_timestamp: str | None (ISO format)
          - For each index symbol in SYMBOL_TO_TOKEN: key lowercased with LTP
        """
        calendar_says_open = self._calendar.is_market_open()

        # ── 1. Try LIVE_QUOTES first (WebSocket tick data) ──────────
        live_data = self._get_live_quotes()
        if live_data is not None:
            quote_ts = live_data.get("timestamp")
            tick_age = self._tick_age_seconds(quote_ts)
            tick_is_fresh = (
                tick_age is not None
                and tick_age <= self.TICK_STALE_THRESHOLD_SECONDS
            )

            if calendar_says_open:
                if tick_is_fresh:
                    market_open = True
                    feed_status = "LIVE"
                    data_source = "live"
                else:
                    # Exchange open but no fresh ticks — likely an unlisted holiday or feed down.
                    market_open = False
                    feed_status = "STALE"
                    data_source = "live"
            else:
                # Exchange is closed. Fresh websocket ticks are simply the latest cached values.
                market_open = False
                feed_status = "SNAPSHOT"
                data_source = "live_cache"

            return self._build_response_from_data(
                market_open=market_open,
                feed_status=feed_status,
                data_source=data_source,
                data=live_data,
            )

        # ── 2. Always try REST refresh when LIVE_QUOTES is empty ────
        rest_data = self._get_rest_quotes()
        if rest_data is not None:
            quote_ts = rest_data.get("timestamp")
            tick_age = self._tick_age_seconds(quote_ts)
            tick_is_fresh = (
                tick_age is not None
                and tick_age <= self.TICK_STALE_THRESHOLD_SECONDS
            )

            if calendar_says_open:
                if tick_is_fresh:
                    market_open = True
                    feed_status = "REST"
                    data_source = "rest"
                else:
                    # Exchange open but REST data is stale (should not happen often)
                    market_open = False
                    feed_status = "STALE"
                    data_source = "rest"
            else:
                # Exchange closed — REST data is a snapshot.
                market_open = False
                feed_status = "REST"
                data_source = "rest"

            return self._build_response_from_data(
                market_open=market_open,
                feed_status=feed_status,
                data_source=data_source,
                data=rest_data,
            )

        # ── 3. Fall back to snapshot (last persisted state) ─────────
        snapshot_data = self._get_snapshot()
        if snapshot_data is not None:
            market_open = False  # No fresh data → cannot claim open
            return self._build_response_from_data(
                market_open=market_open,
                feed_status="SNAPSHOT",
                data_source="snapshot",
                data=snapshot_data,
            )

        # ── 4. Nothing available — return all indices as None ──────
        return self._build_response_from_data(
            market_open=False,
            feed_status="OFFLINE",
            data_source="none",
            data={"timestamp": None},
        )

    # ── Internal: helpers ──────────────────────────────────────

    @staticmethod
    def _tick_age_seconds(quote_timestamp: Any) -> float | None:
        """Compute age in seconds of a quote timestamp.

        Accepts ISO strings, epoch floats, or None.
        """
        if quote_timestamp is None:
            return None
        try:
            if isinstance(quote_timestamp, str):
                ts = datetime.fromisoformat(quote_timestamp.replace("Z", "+00:00"))
            elif isinstance(quote_timestamp, (int, float)):
                ts = datetime.fromtimestamp(quote_timestamp, tz=timezone.utc)
            else:
                return None
            return (datetime.now(timezone.utc) - ts).total_seconds()
        except (ValueError, TypeError, OSError):
            return None

    def _build_response_from_data(self, market_open: bool, feed_status: str,
                                  data_source: str, data: dict[str, Any]) -> dict[str, Any]:
        """Construct the final response from a flat data dict (timestamp + symbols)."""
        result: dict[str, Any] = {
            "market_open": market_open,
            "feed_status": feed_status,
            "data_source": data_source,
            "quote_timestamp": data.get("timestamp"),
        }
        # Add each index (lowercased) with its LTP (or None)
        for symbol in _INDEX_SYMBOLS:
            result[symbol.lower()] = data.get(symbol.lower())
        return result

    # ── Internal: LIVE_QUOTES ──────────────────────────────────

    def _get_live_quotes(self) -> dict[str, Any] | None:
        """Read index quotes from LIVE_QUOTES (fallback to LAST_KNOWN_QUOTES).

        Returns a flat dict:
          - "timestamp": the most recent timestamp (ISO) among the quotes
          - For each index symbol (lowercased): LTP value
        Returns None if no index data is present in either cache.
        """
        quotes: dict[str, dict | None] = {}
        best_timestamp: float | None = None

        with MARKET_STATE_LOCK:
            for symbol, token in _SYMBOL_TO_TOKEN.items():
                # Try LIVE_QUOTES by symbol, token (int), token (str), then LAST_KNOWN_QUOTES
                quote = (
                    LIVE_QUOTES.get(symbol)
                    or LIVE_QUOTES.get(token)
                    or LIVE_QUOTES.get(str(token))
                    or LAST_KNOWN_QUOTES.get(symbol)
                )
                quotes[symbol] = quote
                if quote and isinstance(quote, dict):
                    ts = quote.get("timestamp")
                    if ts is not None:
                        try:
                            if isinstance(ts, str):
                                dt = datetime.fromisoformat(ts.replace("Z", "+00:00"))
                                ts_epoch = dt.timestamp()
                            else:
                                ts_epoch = float(ts)
                            if best_timestamp is None or ts_epoch > best_timestamp:
                                best_timestamp = ts_epoch
                        except (ValueError, TypeError):
                            pass

        # Build the flat response
        result: dict[str, Any] = {}
        timestamp_str = None
        if best_timestamp is not None:
            timestamp_str = datetime.fromtimestamp(best_timestamp, tz=timezone.utc).isoformat()
        result["timestamp"] = timestamp_str

        any_found = False
        for symbol, quote in quotes.items():
            ltp = None
            if quote and isinstance(quote, dict):
                val = quote.get("ltp")
                if val is not None:
                    try:
                        val_float = float(val)
                        if val_float > 0:  # reject zero/negative
                            ltp = val_float
                            any_found = True
                    except (TypeError, ValueError):
                        pass
            result[symbol.lower()] = ltp

        if not any_found:
            return None
        return result

    # ── Internal: REST Quote ───────────────────────────────────

    def _get_rest_quotes(self) -> dict[str, Any] | None:
        """Fetch index quotes via KiteConnect REST API using numeric instrument tokens.

        Uses a simple TTL-based cache to avoid excessive API calls.
        Returns a flat dict with timestamp and all index LTPs (lowercased keys).
        Returns None if the REST call fails (auth issue, network, etc.).
        """
        now = time.time()
        if self._rest_cache is not None and (now - self._last_rest_refresh) < self._rest_cache_ttl:
            return self._rest_cache

        try:
            # Use the injected authenticated client from lifecycle if available
            if self._kite_client is not None:
                client = self._kite_client
            else:
                from backend_v2.broker.zerodha.kite_client import KiteClient
                client = KiteClient()

            # Use numeric tokens (works with Kite's ltp endpoint)
            tokens = list(_INDEX_TOKENS.keys())
            result = client._call("ltp", tokens)

            if not result or not isinstance(result, dict):
                logger.warning("REST ltp() returned empty or unexpected result: %s", type(result).__name__)
                return None

            payload: dict[str, Any] = {}
            payload["timestamp"] = datetime.now(timezone.utc).isoformat()

            any_found = False
            # result keys are token strings, values contain last_price (or ltp)
            for token_str, quote_data in result.items():
                try:
                    token_int = int(token_str)
                except (ValueError, TypeError):
                    continue

                symbol = _INDEX_TOKENS.get(token_int)
                if not symbol:
                    continue  # not one of our known indices

                ltp_val = None
                if isinstance(quote_data, dict):
                    ltp_val = (
                        quote_data.get("last_price")
                        or quote_data.get("ltp")
                        or quote_data.get("ohlc", {}).get("close")
                    )
                if ltp_val is not None:
                    try:
                        ltp_val = float(ltp_val)
                        if ltp_val > 0:
                            payload[symbol.lower()] = ltp_val
                            any_found = True
                        else:
                            payload[symbol.lower()] = None
                    except (TypeError, ValueError):
                        payload[symbol.lower()] = None
                else:
                    payload[symbol.lower()] = None

            # Ensure all symbols are present (some may be missing)
            for symbol in _INDEX_SYMBOLS:
                if symbol.lower() not in payload:
                    payload[symbol.lower()] = None

            if not any_found:
                logger.warning("REST ltp() returned no usable index data")
                self._rest_cache = None
                return None

            self._rest_cache = payload
            self._last_rest_refresh = now
            logger.info("REST index quote refresh succeeded for %d symbols", len(payload)-1)
            return payload

        except Exception:
            logger.exception("REST quote refresh failed (market closed fallback)")
            self._rest_cache = None
            return None

    # ── Internal: Snapshot ─────────────────────────────────────

    def _get_snapshot(self) -> dict[str, Any] | None:
        """Load the last persisted snapshot from MarketSnapshotService.

        Returns a flat dict with timestamp and all index LTPs (lowercased keys).
        Returns None if no snapshot service is injected or no snapshot exists.
        """
        if self._snapshot_service is None:
            return None
        try:
            snapshot = self._snapshot_service.load()
            if snapshot is None:
                return None
            indices = snapshot.get("indices", {})
            payload: dict[str, Any] = {}
            payload["timestamp"] = snapshot.get("timestamp")

            any_found = False
            for symbol in _INDEX_SYMBOLS:
                entry = indices.get(symbol)
                ltp = None
                if entry and isinstance(entry, dict):
                    val = entry.get("ltp")
                    if val is not None:
                        try:
                            val_float = float(val)
                            if val_float > 0:
                                ltp = val_float
                                any_found = True
                        except (TypeError, ValueError):
                            pass
                payload[symbol.lower()] = ltp

            if not any_found:
                return None
            return payload

        except Exception:
            logger.exception("Failed to load market snapshot")
            return None


# ── Global Singleton ────────────────────────────────────────────────

market_status_service = MarketStatusService()