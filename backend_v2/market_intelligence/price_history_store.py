"""In-memory price history store for BreadthEngine.

Maintains per-symbol OHLC history for EMA computation, 52-week high/low
tracking, and gap detection.

This is a lightweight in-memory store. For production with large universes,
this should be replaced with a persistent time-series database.
"""

from __future__ import annotations

import time
import logging
from collections import defaultdict, deque
from threading import RLock
from typing import Any

logger = logging.getLogger(__name__)

# Maximum number of daily bars to keep per symbol
MAX_DAILY_BARS = 260  # ~1 year of trading days

# Maximum number of intraday ticks to keep per symbol
MAX_TICK_HISTORY = 1000


class PriceHistoryStore:
    """In-memory store for per-symbol price history.

    Thread-safe. Maintains:
    - Daily OHLC bars (for 52-week highs/lows, EMA)
    - Tick history (for intraday computations)
    - Previous close (for gap detection, advancers/decliners)
    """

    def __init__(self) -> None:
        self._lock = RLock()
        # symbol -> deque of daily OHLC bars
        # Each bar: {"date": "YYYY-MM-DD", "open": float, "high": float, "low": float, "close": float, "volume": int}
        self._daily_bars: dict[str, deque[dict[str, Any]]] = {}

        # symbol -> last close price (for advancers/decliners)
        self._prev_close: dict[str, float] = {}

        # symbol -> list of recent ticks (for intraday computation)
        self._ticks: dict[str, deque[dict[str, Any]]] = {}

        # symbol -> 52-week high/low
        self._high_52w: dict[str, float] = {}
        self._low_52w: dict[str, float] = {}

        # symbol -> current session open price
        self._session_open: dict[str, float] = {}

        # Track which symbols have been initialized
        self._initialized: set[str] = set()

    # ── Lifecycle ──────────────────────────────────────────────

    def initialize(self) -> None:
        """Initialize the store. Currently a no-op.

        Future: load persisted OHLC data from disk.
        """
        with self._lock:
            self._daily_bars.clear()
            self._prev_close.clear()
            self._ticks.clear()
            self._high_52w.clear()
            self._low_52w.clear()
            self._session_open.clear()
            self._initialized.clear()
        logger.info("PriceHistoryStore initialized")

    def reset_session(self) -> None:
        """Reset intraday state for a new trading session.

        Called on MARKET_OPEN. Preserves daily bars and 52-week data.
        """
        with self._lock:
            self._session_open.clear()
            self._ticks.clear()
        logger.info("PriceHistoryStore session reset")

    # ── Tick ingestion ─────────────────────────────────────────

    def record_tick(self, symbol: str, tick: dict[str, Any]) -> None:
        """Record a tick for a symbol.

        Args:
            symbol: Trading symbol (e.g. "RELIANCE", "NIFTY")
            tick: Normalized tick dict with ltp, volume, timestamp
        """
        ltp = tick.get("ltp")
        if ltp is None:
            return

        with self._lock:
            # Track ticks for intraday use
            if symbol not in self._ticks:
                self._ticks[symbol] = deque(maxlen=MAX_TICK_HISTORY)
            self._ticks[symbol].append({
                "ltp": float(ltp),
                "volume": int(tick.get("volume", 0)),
                "timestamp": tick.get("timestamp", time.time()),
            })

            # Update 52-week high/low
            price = float(ltp)
            if symbol not in self._high_52w or price > self._high_52w[symbol]:
                self._high_52w[symbol] = price
            if symbol not in self._low_52w or price < self._low_52w[symbol]:
                self._low_52w[symbol] = price

            # Track session open (first tick of the day)
            if symbol not in self._session_open:
                self._session_open[symbol] = price

            self._initialized.add(symbol)

    def record_daily_bar(self, symbol: str, bar: dict[str, Any]) -> None:
        """Record a completed daily OHLC bar.

        Args:
            symbol: Trading symbol
            bar: Dict with keys: date, open, high, low, close, volume
        """
        with self._lock:
            if symbol not in self._daily_bars:
                self._daily_bars[symbol] = deque(maxlen=MAX_DAILY_BARS)
            self._daily_bars[symbol].append(dict(bar))

            # Update previous close
            close = bar.get("close")
            if close is not None:
                self._prev_close[symbol] = float(close)

            # Recompute 52-week high/low from daily bars
            self._recompute_52w(symbol)

    def set_prev_close(self, symbol: str, close_price: float) -> None:
        """Set the previous close price for a symbol.

        Called during initialization or from market data.
        """
        with self._lock:
            self._prev_close[symbol] = float(close_price)

    # ── Read API ───────────────────────────────────────────────

    def get_prev_close(self, symbol: str) -> float | None:
        """Get the previous close price for a symbol."""
        with self._lock:
            return self._prev_close.get(symbol)

    def get_current_price(self, symbol: str) -> float | None:
        """Get the latest known price for a symbol."""
        with self._lock:
            ticks = self._ticks.get(symbol)
            if ticks:
                return ticks[-1]["ltp"]
            return None

    def get_session_open(self, symbol: str) -> float | None:
        """Get the session open price (first tick of the day)."""
        with self._lock:
            return self._session_open.get(symbol)

    def get_high_52w(self, symbol: str) -> float | None:
        """Get the 52-week high for a symbol."""
        with self._lock:
            return self._high_52w.get(symbol)

    def get_low_52w(self, symbol: str) -> float | None:
        """Get the 52-week low for a symbol."""
        with self._lock:
            return self._low_52w.get(symbol)

    def get_close_history(self, symbol: str, periods: int = 200) -> list[float]:
        """Get the last N daily close prices for a symbol.

        Args:
            symbol: Trading symbol
            periods: Number of periods to return

        Returns:
            List of close prices, most recent last
        """
        with self._lock:
            bars = self._daily_bars.get(symbol)
            if not bars:
                return []
            closes = [b["close"] for b in bars if "close" in b]
            return closes[-periods:] if len(closes) > periods else closes

    def is_at_52w_high(self, symbol: str, price: float) -> bool:
        """Check if a price is at the 52-week high."""
        with self._lock:
            high = self._high_52w.get(symbol)
            if high is None:
                return False
            return price >= high * 0.999  # Within 0.1% of 52w high

    def is_at_52w_low(self, symbol: str, price: float) -> bool:
        """Check if a price is at the 52-week low."""
        with self._lock:
            low = self._low_52w.get(symbol)
            if low is None:
                return False
            return price <= low * 1.001  # Within 0.1% of 52w low

    def get_known_symbols(self) -> set[str]:
        """Get the set of symbols that have been seen."""
        with self._lock:
            return set(self._initialized)

    # ── Internal ───────────────────────────────────────────────

    def _recompute_52w(self, symbol: str) -> None:
        """Recompute 52-week high/low from daily bars."""
        bars = self._daily_bars.get(symbol)
        if not bars:
            return
        highs = [b["high"] for b in bars if "high" in b]
        lows = [b["low"] for b in bars if "low" in b]
        if highs:
            self._high_52w[symbol] = max(highs)
        if lows:
            self._low_52w[symbol] = min(lows)


# Global singleton
price_history_store = PriceHistoryStore()
