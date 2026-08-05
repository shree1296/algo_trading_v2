"""RelativeStrengthEngine — single owner of relative strength calculations.

This is a PURE COMPUTATION engine. It has NO awareness of:
- REST APIs
- FastAPI
- Frontend contracts
- UI components

It consumes the authoritative SectorIndexRegistry (dynamic NIFTY sector
indices), the market cache (real sector index LTP), and the price history
store, and computes relative strength rankings vs the NIFTY benchmark.

Single ownership:
- relative strength score (vs benchmark)
- sector/industry ranking by RS
- momentum score
- trend classification
- leadership score
- composite RS score
"""

from __future__ import annotations

import time
import uuid
from datetime import datetime, timezone
from typing import Any

from backend_v2.core.contracts.market_relative_strength import (
    RelativeStrengthSnapshot,
    RelativeStrengthItem,
)
from backend_v2.market_intelligence.sector_index_registry import sector_index_registry

logger = __import__("logging").getLogger(__name__)

# Benchmark symbol (canonical NIFTY index)
BENCHMARK_SYMBOL = "NIFTY"

# RS score weights
RS_WEIGHT_PRICE = 0.50   # relative price change vs benchmark
RS_WEIGHT_MOMENTUM = 0.30  # momentum contribution
RS_WEIGHT_VOLUME = 0.10  # participation (volume) contribution
RS_WEIGHT_TREND = 0.10   # trend direction contribution


class RelativeStrengthEngine:
    """Pure computation engine for relative strength.

    Thread-safe. Stateless. Reads sector identity from SectorIndexRegistry
    and live prices from MarketCache.
    """

    # ---- Public API ----

    def compute(
        self,
        market_cache: Any = None,
        price_history_store: Any = None,
        breadth: dict[str, Any] | None = None,
        composite: dict[str, Any] | None = None,
    ) -> RelativeStrengthSnapshot:
        """Compute relative strength rankings vs NIFTY benchmark.

        Args:
            market_cache: MarketCache instance for live sector index quotes.
            price_history_store: PriceHistoryStore for historical data.
            breadth: Latest breadth snapshot (from BreadthEngine).
            composite: Latest composite strength snapshot.

        Returns:
            RelativeStrengthSnapshot with ranked industries.
        """
        start_time = time.perf_counter()
        trace_id = uuid.uuid4().hex[:12]
        errors: list[str] = []
        warnings: list[str] = []

        benchmark = self._get_benchmark_metrics(market_cache, price_history_store)
        if benchmark is None:
            warnings.append("NIFTY benchmark data unavailable — using neutral benchmark")
            benchmark = {"today_return": 0.0, "momentum": 0.0}

        all_sectors = sector_index_registry.get_all_sectors()
        if not all_sectors:
            errors.append("SectorIndexRegistry resolved no sectors")
            return self._empty_snapshot(errors, trace_id, start_time)

        items: list[RelativeStrengthItem] = []
        for sector in all_sectors:
            try:
                item = self._compute_sector_rs(
                    sector=sector,
                    market_cache=market_cache,
                    price_history_store=price_history_store,
                    benchmark=benchmark,
                    breadth=breadth,
                    composite=composite,
                )
                items.append(item)
            except Exception as exc:
                warnings.append(f"Sector '{sector}' RS computation failed: {exc}")

        # Backend-owned ranking (descending by score)
        items.sort(key=lambda i: i.score, reverse=True)
        for idx, item in enumerate(items):
            item.rank = idx + 1

        # Confidence from live quote availability
        confidence = self._compute_confidence(market_cache, all_sectors, warnings)

        latency_ms = self._elapsed(start_time)

        return RelativeStrengthSnapshot(
            items=items,
            item_count=len(items),
            timestamp=datetime.now(timezone.utc).isoformat(),
            engine_version="1.0.0",
            latency_ms=round(latency_ms, 2),
            confidence=round(confidence, 1),
            trace_id=trace_id,
            benchmark=BENCHMARK_SYMBOL,
            errors=errors,
            warnings=warnings,
        )

    # ---- Benchmark ----

    @staticmethod
    def _get_benchmark_metrics(
        market_cache: Any,
        price_history_store: Any,
    ) -> dict[str, float] | None:
        """Get benchmark (NIFTY) today return and momentum."""
        quote = None
        if market_cache:
            try:
                quote = market_cache.get_quote(BENCHMARK_SYMBOL)
            except Exception:
                quote = None
        if not quote:
            return None

        try:
            ltp = float(quote.get("ltp", 0) or 0)
        except (TypeError, ValueError):
            return None
        if ltp <= 0:
            return None

        prev_close = None
        try:
            raw = quote.get("_raw") or {}
            ohlc = raw.get("ohlc") or {}
            prev_close = ohlc.get("close")
            if prev_close:
                prev_close = float(prev_close)
        except (TypeError, ValueError):
            prev_close = None
        if prev_close is None:
            try:
                prev_close = float(quote.get("previous_price", 0) or 0)
            except (TypeError, ValueError):
                prev_close = None
        if prev_close is None and price_history_store is not None:
            try:
                prev_close = price_history_store.get_prev_close(BENCHMARK_SYMBOL)
            except Exception:
                prev_close = None
        if not prev_close or prev_close <= 0:
            return None

        today_return = ((ltp - prev_close) / prev_close) * 100.0
        return {"today_return": today_return, "momentum": today_return}

    # ---- Per-sector computation ----

    def _compute_sector_rs(
        self,
        sector: str,
        market_cache: Any,
        price_history_store: Any,
        benchmark: dict[str, float],
        breadth: dict[str, Any] | None,
        composite: dict[str, Any] | None,
    ) -> RelativeStrengthItem:
        symbols = sector_index_registry.get_symbols_for_sector(sector)
        if not symbols:
            return RelativeStrengthItem(industry=sector, rank=999, trend="Sideways", score=0.0)

        total_return = 0.0
        total_volume = 0.0
        active = 0
        for sym in symbols:
            try:
                metrics = self._get_symbol_metrics(sym, market_cache, price_history_store)
                if metrics is None:
                    continue
                total_return += metrics["today_return"]
                total_volume += metrics.get("volume", 0.0)
                active += 1
            except Exception:
                continue

        if active == 0:
            return RelativeStrengthItem(industry=sector, rank=999, trend="Sideways", score=0.0)

        avg_return = total_return / active
        avg_momentum = avg_return  # intraday ROC (runtime limitation)
        avg_volume = total_volume / active

        # Excess return vs benchmark (relative strength)
        excess = avg_return - benchmark.get("today_return", 0.0)

        # Relative strength score (0-100)
        strength = max(0.0, min(100.0, 50.0 + excess * 5.0))

        # Momentum score (0-100)
        momentum_score = max(0.0, min(100.0, 50.0 + avg_momentum * 3.0))

        # Volume participation score (0-100)
        volume_score = min(100.0, avg_volume / 1e7 * 100.0) if avg_volume > 0 else 0.0

        # Trend classification
        trend = self._classify_trend(avg_momentum, excess)

        # Leadership score (0-100)
        leadership = max(0.0, min(100.0, 50.0 + excess * 3.0 + (10.0 if trend == "Up" else 0.0)))

        # Composite score
        score = (
            RS_WEIGHT_PRICE * strength
            + RS_WEIGHT_MOMENTUM * momentum_score
            + RS_WEIGHT_VOLUME * volume_score
            + RS_WEIGHT_TREND * leadership
        )
        score = max(0.0, min(100.0, score))

        return RelativeStrengthItem(
            rank=0,
            industry=sector,
            strength=round(strength, 1),
            momentum=round(momentum_score, 1),
            volume=round(avg_volume, 0),
            trend=trend,
            leadership=round(leadership, 1),
            score=round(score, 1),
        )

    # ---- Symbol metrics ----

    @staticmethod
    def _get_symbol_metrics(
        symbol: str,
        market_cache: Any,
        price_history_store: Any,
    ) -> dict[str, float] | None:
        quote = None
        if market_cache:
            try:
                quote = market_cache.get_quote(symbol)
            except Exception:
                quote = None
        if not quote:
            return None

        try:
            ltp = float(quote.get("ltp", 0) or 0)
            volume = float(quote.get("volume", 0) or 0)
        except (TypeError, ValueError):
            return None
        if ltp <= 0:
            return None

        prev_close = None
        try:
            raw = quote.get("_raw") or {}
            ohlc = raw.get("ohlc") or {}
            prev_close = ohlc.get("close")
            if prev_close:
                prev_close = float(prev_close)
        except (TypeError, ValueError):
            prev_close = None
        if prev_close is None:
            try:
                prev_close = float(quote.get("previous_price", 0) or 0)
            except (TypeError, ValueError):
                prev_close = None
        if prev_close is None and price_history_store is not None:
            try:
                prev_close = price_history_store.get_prev_close(symbol)
            except Exception:
                prev_close = None
        if not prev_close or prev_close <= 0:
            return None

        return {
            "today_return": ((ltp - prev_close) / prev_close) * 100.0,
            "momentum": ((ltp - prev_close) / prev_close) * 100.0,
            "volume": volume,
        }

    # ---- Helpers ----

    @staticmethod
    def _classify_trend(momentum: float, excess: float) -> str:
        if momentum > 0.5 and excess > 0:
            return "Up"
        elif momentum < -0.5 and excess < 0:
            return "Down"
        return "Sideways"

    @staticmethod
    def _compute_confidence(market_cache: Any, all_sectors: list[str], warnings: list[str]) -> float:
        if market_cache is None:
            warnings.append("No market cache available — confidence reduced")
            return 30.0
        try:
            active = 0
            for sector in all_sectors:
                symbols = sector_index_registry.get_symbols_for_sector(sector)
                for sym in symbols:
                    if market_cache.get_quote(sym):
                        active += 1
                        break
            ratio = active / len(all_sectors) if all_sectors else 0.0
            return min(100.0, 30.0 + ratio * 70.0)
        except Exception:
            return 30.0

    @staticmethod
    def _empty_snapshot(errors: list[str], trace_id: str, start_time: float) -> RelativeStrengthSnapshot:
        return RelativeStrengthSnapshot(
            items=[],
            item_count=0,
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
relative_strength_engine = RelativeStrengthEngine()

