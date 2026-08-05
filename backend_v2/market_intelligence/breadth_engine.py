"""BreadthEngine — single owner of market breadth metrics.

This is a PURE COMPUTATION engine. It has NO awareness of:
- REST APIs
- FastAPI
- Frontend contracts
- UI components

It reads from MarketCache and PriceHistoryStore, computes breadth metrics,
and returns a MarketBreadthSnapshot. The BreadthManager handles EventBus
subscriptions and publishing.

Single ownership:
- advancers, decliners, advance_decline_ratio
- 52-week highs, 52-week lows
- Above 20 EMA, 50 EMA, 200 EMA
- Gap up, gap down
- Breadth score (composite)
- Average volume
"""

from __future__ import annotations

import time
import logging
import math
from datetime import datetime, timezone
from typing import Any

from backend_v2.core.contracts.market_breadth import MarketBreadthSnapshot
from backend_v2.market_intelligence.price_history_store import price_history_store

logger = logging.getLogger(__name__)

# Gap detection threshold: price change from prev close to session open
GAP_UP_THRESHOLD = 0.005  # 0.5%
GAP_DOWN_THRESHOLD = 0.005  # 0.5%

# Minimum number of close prices needed for EMA computation
MIN_EMA_PERIODS = {
    20: 20,
    50: 50,
    200: 200,
}


class BreadthEngine:
    """Pure computation engine for market breadth.

    Thread-safe. Stateless (all state is in PriceHistoryStore and MarketCache).
    """

    # ── Public API ─────────────────────────────────────────────

    def compute(
        self,
        quotes: dict[str, dict[str, Any]],
        symbols: list[str],
    ) -> MarketBreadthSnapshot:
        """Compute market breadth from the given quotes and price history.

        Args:
            quotes: dict[symbol, quote_dict] — current market data
            symbols: List of symbols to include in breadth computation

        Returns:
            MarketBreadthSnapshot with all breadth fields populated
        """
        start_time = time.perf_counter()
        errors: list[str] = []
        warnings: list[str] = []

        if not symbols:
            warnings.append("No symbols provided for breadth computation")
            return self._empty_snapshot(warnings=warnings, latency_ms=self._elapsed(start_time))

        # Initialize counters
        advancers = 0
        decliners = 0
        new_highs = 0
        new_lows = 0
        above_20 = 0
        above_50 = 0
        above_200 = 0
        gap_up = 0
        gap_down = 0
        total_volume = 0.0
        symbols_with_volume = 0

        for symbol in symbols:
            try:
                quote = quotes.get(symbol)
                if not quote:
                    continue

                ltp = self._safe_float(quote.get("ltp"))
                if ltp is None or ltp <= 0:
                    continue

                # ── Advance/Decline ──────────────────────────────
                prev_close = price_history_store.get_prev_close(symbol)
                if prev_close is not None and prev_close > 0:
                    if ltp > prev_close:
                        advancers += 1
                    elif ltp < prev_close:
                        decliners += 1

                # ── 52-week High/Low ─────────────────────────────
                if price_history_store.is_at_52w_high(symbol, ltp):
                    new_highs += 1
                if price_history_store.is_at_52w_low(symbol, ltp):
                    new_lows += 1

                # ── EMA Crosses ──────────────────────────────────
                closes = price_history_store.get_close_history(symbol, periods=200)
                if len(closes) >= MIN_EMA_PERIODS[20]:
                    ema20 = self._ema(closes, 20)
                    if ema20 is not None and ltp > ema20:
                        above_20 += 1
                if len(closes) >= MIN_EMA_PERIODS[50]:
                    ema50 = self._ema(closes, 50)
                    if ema50 is not None and ltp > ema50:
                        above_50 += 1
                if len(closes) >= MIN_EMA_PERIODS[200]:
                    ema200 = self._ema(closes, 200)
                    if ema200 is not None and ltp > ema200:
                        above_200 += 1

                # ── Gap Detection ────────────────────────────────
                session_open = price_history_store.get_session_open(symbol)
                if session_open is not None and prev_close is not None and prev_close > 0:
                    gap_pct = (session_open - prev_close) / prev_close
                    if gap_pct > GAP_UP_THRESHOLD:
                        gap_up += 1
                    elif gap_pct < -GAP_DOWN_THRESHOLD:
                        gap_down += 1

                # ── Volume ───────────────────────────────────────
                volume = self._safe_int(quote.get("volume"))
                if volume is not None and volume > 0:
                    total_volume += volume
                    symbols_with_volume += 1

            except Exception as exc:
                errors.append(f"Error processing {symbol}: {exc}")
                continue

        # ── Compute aggregate metrics ───────────────────────────
        total = len(symbols)
        ad_ratio = advancers / max(decliners, 1)
        avg_volume = total_volume / max(symbols_with_volume, 1)

        # Breadth score: composite of advancers ratio, new highs ratio, EMA ratio
        advancers_ratio = advancers / max(total, 1)
        new_highs_ratio = new_highs / max(total, 1)
        ema_ratio = above_20 / max(total, 1)
        breadth_score = min(100.0, (advancers_ratio + new_highs_ratio + ema_ratio) / 3.0 * 100.0)

        latency_ms = self._elapsed(start_time)

        return MarketBreadthSnapshot(
            advancers=advancers,
            decliners=decliners,
            advance_decline_ratio=round(ad_ratio, 2),
            total_universe=total,
            new_highs_52w=new_highs,
            new_lows_52w=new_lows,
            above_20_ema=above_20,
            above_50_ema=above_50,
            above_200_ema=above_200,
            gap_up=gap_up,
            gap_down=gap_down,
            breadth_score=round(breadth_score, 1),
            average_volume=round(avg_volume, 0),
            timestamp=datetime.now(timezone.utc).isoformat(),
            engine_version="1.0.0",
            latency_ms=round(latency_ms, 2),
            errors=errors,
            warnings=warnings,
        )

    # ── EMA Computation ────────────────────────────────────────

    @staticmethod
    def _ema(prices: list[float], period: int) -> float | None:
        """Compute exponential moving average.

        Args:
            prices: List of close prices, most recent LAST
            period: EMA period (e.g. 20, 50, 200)

        Returns:
            Current EMA value, or None if insufficient data
        """
        if len(prices) < period:
            return None

        multiplier = 2.0 / (period + 1.0)
        ema = sum(prices[-period:]) / period  # SMA seed

        # Apply EMA formula from seed onward
        for price in prices[-(period - 1):]:
            ema = (price - ema) * multiplier + ema

        return ema

    # ── Helpers ────────────────────────────────────────────────

    @staticmethod
    def _safe_float(value: Any) -> float | None:
        """Safely convert a value to float."""
        if value is None:
            return None
        try:
            val = float(value)
            return val if math.isfinite(val) else None
        except (TypeError, ValueError, OverflowError):
            return None

    @staticmethod
    def _safe_int(value: Any) -> int | None:
        """Safely convert a value to int."""
        if value is None:
            return None
        try:
            val = int(value)
            return val if math.isfinite(val) else None
        except (TypeError, ValueError, OverflowError):
            return None

    @staticmethod
    def _elapsed(start: float) -> float:
        """Compute elapsed time in milliseconds."""
        return (time.perf_counter() - start) * 1000.0

    @staticmethod
    def _empty_snapshot(
        warnings: list[str] | None = None,
        errors: list[str] | None = None,
        latency_ms: float = 0.0,
    ) -> MarketBreadthSnapshot:
        """Return an empty snapshot with context."""
        return MarketBreadthSnapshot(
            timestamp=datetime.now(timezone.utc).isoformat(),
            engine_version="1.0.0",
            latency_ms=latency_ms,
            errors=errors or [],
            warnings=warnings or [],
        )


# Global singleton
breadth_engine = BreadthEngine()
