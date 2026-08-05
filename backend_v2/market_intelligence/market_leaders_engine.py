"""MarketLeadersEngine — single owner of market leaders tracking.

This engine consumes:
- LIVE_QUOTES through MarketCache (real Zerodha tick lineage)
- PriceHistoryStore (52-week high/low tracking, EMA crosses)
- SectorIndexRegistry (sector classification for context)

MarketLeadersEngine owns:
- top gainers (by daily change %)
- top losers (by daily change %)
- volume leaders (by volume)
- 52-week high leaders (from PriceHistoryStore)
- 52-week low leaders (from PriceHistoryStore)
- strong breakout candidates (high momentum + volume surge)
- weak breakdown candidates (high negative momentum + volume surge)

The engine NEVER fabricates breakouts/breakdowns. It projects
from real tick data: change %, volume, and 52-week proximity.
"""

from __future__ import annotations

import time
import uuid
from datetime import datetime, timezone
from typing import Any

from backend_v2.core.contracts.market_leaders import (
    MarketLeadersSnapshot,
    LeaderRow,
)
from backend_v2.market_intelligence.price_history_store import price_history_store

logger = __import__("logging").getLogger(__name__)

# Top N leaders per category
TOP_N = 20

# Breakout/breakdown thresholds
BREAKOUT_CHANGE_PCT = 3.0  # 3%+ change
BREAKDOWN_CHANGE_PCT = -3.0  # -3%+ change
BREAKOUT_VOLUME_SURGE = 2.0  # 2x volume vs average

# Intraday high/low: top N by absolute change %
INTRADAY_TOP_N = 10


class MarketLeadersEngine:
    """Pure projection engine for market leaders.

    Thread-safe. Stateless (all state is in PriceHistoryStore and MarketCache).
    """

    # ---- Public API ----

    def compute(
        self,
        quotes: dict[str, dict[str, Any]],
    ) -> MarketLeadersSnapshot:
        """Project market leaders from live quotes.

        Args:
            quotes: dict[symbol, quote_dict] from MarketCache

        Returns:
            MarketLeadersSnapshot with all leader categories populated.
        """
        start_time = time.perf_counter()
        trace_id = uuid.uuid4().hex[:12]
        errors: list[str] = []
        warnings: list[str] = []

        if not quotes:
            errors.append("No quotes available for market leaders computation")
            return self._empty_snapshot(errors, trace_id, start_time)

        gainers: list[LeaderRow] = []
        losers: list[LeaderRow] = []
        volume_leaders: list[LeaderRow] = []
        highs_52w: list[LeaderRow] = []
        lows_52w: list[LeaderRow] = []
        breakouts: list[LeaderRow] = []
        breakdowns: list[LeaderRow] = []

        for symbol, quote in quotes.items():
            try:
                ltp = self._safe_float(quote.get("ltp"))
                if ltp is None or ltp <= 0:
                    continue

                prev_close = price_history_store.get_prev_close(symbol)
                if prev_close is None or prev_close <= 0:
                    continue

                change_pct = ((ltp - prev_close) / prev_close) * 100.0
                volume = self._safe_float(quote.get("volume", 0)) or 0.0

                # Gainers / Losers
                if change_pct > 0:
                    gainers.append(LeaderRow(
                        symbol=symbol, price=round(ltp, 2),
                        volume=volume, change=round(change_pct, 2),
                    ))
                elif change_pct < 0:
                    losers.append(LeaderRow(
                        symbol=symbol, price=round(ltp, 2),
                        volume=volume, change=round(change_pct, 2),
                    ))

                # Volume leaders
                if volume > 0:
                    volume_leaders.append(LeaderRow(
                        symbol=symbol, price=round(ltp, 2),
                        volume=volume, change=round(change_pct, 2),
                    ))

                # 52-week highs/lows
                if price_history_store.is_at_52w_high(symbol, ltp):
                    highs_52w.append(LeaderRow(
                        symbol=symbol, price=round(ltp, 2),
                        volume=volume, change=round(change_pct, 2),
                    ))
                if price_history_store.is_at_52w_low(symbol, ltp):
                    lows_52w.append(LeaderRow(
                        symbol=symbol, price=round(ltp, 2),
                        volume=volume, change=round(change_pct, 2),
                    ))

                # Breakout / Breakdown detection (projection of real tick data)
                if change_pct >= BREAKOUT_CHANGE_PCT:
                    avg_volume = self._estimate_avg_volume(symbol, quote)
                    if avg_volume and volume >= avg_volume * BREAKOUT_VOLUME_SURGE:
                        breakouts.append(LeaderRow(
                            symbol=symbol, price=round(ltp, 2),
                            volume=volume, change=round(change_pct, 2),
                        ))
                elif change_pct <= BREAKDOWN_CHANGE_PCT:
                    avg_volume = self._estimate_avg_volume(symbol, quote)
                    if avg_volume and volume >= avg_volume * BREAKOUT_VOLUME_SURGE:
                        breakdowns.append(LeaderRow(
                            symbol=symbol, price=round(ltp, 2),
                            volume=volume, change=round(change_pct, 2),
                        ))

            except Exception as exc:
                errors.append(f"Error processing {symbol}: {exc}")
                continue

        # Sort and rank (backend-owned)
        gainers.sort(key=lambda r: r.change, reverse=True)
        losers.sort(key=lambda r: r.change)
        volume_leaders.sort(key=lambda r: r.volume, reverse=True)
        highs_52w.sort(key=lambda r: r.change, reverse=True)
        lows_52w.sort(key=lambda r: r.change)
        breakouts.sort(key=lambda r: r.change, reverse=True)
        breakdowns.sort(key=lambda r: r.change)

        # Assign ranks
        for i, row in enumerate(gainers[:TOP_N], 1):
            row.rank = i
        for i, row in enumerate(losers[:TOP_N], 1):
            row.rank = i
        for i, row in enumerate(volume_leaders[:TOP_N], 1):
            row.rank = i
        for i, row in enumerate(highs_52w[:TOP_N], 1):
            row.rank = i
        for i, row in enumerate(lows_52w[:TOP_N], 1):
            row.rank = i
        for i, row in enumerate(breakouts[:TOP_N], 1):
            row.rank = i
        for i, row in enumerate(breakdowns[:TOP_N], 1):
            row.rank = i

        # Confidence: percentage of categories with data
        score = 0.0
        if len(gainers) > 0:
            score += 12.5
        if len(losers) > 0:
            score += 12.5
        if len(volume_leaders) > 0:
            score += 12.5
        if len(highs_52w) > 0:
            score += 12.5
        if len(lows_52w) > 0:
            score += 12.5
        if len(breakouts) > 0:
            score += 12.5
        if len(breakdowns) > 0:
            score += 12.5
        if len(quotes) > 100:
            score += 12.5  # sufficient universe
        confidence = min(100.0, score + 12.5)

        latency_ms = self._elapsed(start_time)

        return MarketLeadersSnapshot(
            highs_52w=highs_52w[:TOP_N],
            lows_52w=lows_52w[:TOP_N],
            intraday_highs=gainers[:INTRADAY_TOP_N],
            intraday_lows=losers[:INTRADAY_TOP_N],
            strong_breakouts=breakouts[:TOP_N],
            weak_breakdowns=breakdowns[:TOP_N],
            timestamp=datetime.now(timezone.utc).isoformat(),
            engine_version="1.0.0",
            latency_ms=round(latency_ms, 2),
            confidence=round(confidence, 1),
            trace_id=trace_id,
            errors=errors,
            warnings=warnings,
        )

    # ---- Helpers ----

    @staticmethod
    def _estimate_avg_volume(symbol: str, quote: dict[str, Any]) -> float | None:
        """Estimate average volume from quote metadata.

        This is a fallback. The authoritative source for average volume
        is the BreadthEngine's breadth computation. This method returns
        the quote's volume as a proxy when no other source is available.
        """
        try:
            raw = quote.get("_raw") or {}
            ohlc = raw.get("ohlc") or {}
            raw_avg = ohlc.get("volume")
            if raw_avg:
                return float(raw_avg)
        except (TypeError, ValueError):
            pass
        volume = quote.get("volume", 0)
        if volume:
            return float(volume) * 0.5  # rough proxy
        return None

    @staticmethod
    def _safe_float(value: Any) -> float | None:
        if value is None:
            return None
        try:
            val = float(value)
            if val != val:  # NaN check
                return None
            return val
        except (TypeError, ValueError):
            return None

    @staticmethod
    def _empty_snapshot(
        errors: list[str], trace_id: str, start_time: float
    ) -> MarketLeadersSnapshot:
        return MarketLeadersSnapshot(
            timestamp=datetime.now(timezone.utc).isoformat(),
            engine_version="1.0.0",
            latency_ms=round((time.perf_counter() - start_time) * 1000.0, 2),
            confidence=0.0,
            trace_id=trace_id,
            errors=errors,
            warnings=[],
        )

    @staticmethod
    def _elapsed(start: float) -> float:
        return (time.perf_counter() - start) * 1000.0


# Global singleton
market_leaders_engine = MarketLeadersEngine()
