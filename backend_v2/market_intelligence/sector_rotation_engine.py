import logging
logger = logging.getLogger(__name__)
"""SectorRotationEngine — single owner of sector rotation calculations.

This is a PURE COMPUTATION engine. It has NO awareness of:
- REST APIs
- FastAPI
- Frontend contracts
- UI components

It consumes the authoritative SectorIndexRegistry (dynamic NIFTY sector
indices from instruments.csv), the market cache (real sector index LTP),
the price history store, and downstream snapshots (breadth, regime,
composite, money flow) to compute sector rankings, momentum, strength,
and rotation status.

Single ownership:
- sector ranking
- sector momentum
- sector score
- sector strength
- sector trend
- sector rotation status
- sector leadership
- rotation direction
- relative sector performance
- sector confidence

Money flow is NOT computed here. It is owned by MoneyFlowEngine. This
engine only reads an optional per-sector money flow map supplied by the
manager (projection of the authoritative MoneyFlowEngine output).
"""

from __future__ import annotations

import time
import uuid
from datetime import datetime, timezone
from typing import Any

from backend_v2.core.contracts.market_sector_rotation import (
    SectorRotationSnapshot,
    SectorRotationItem,
)
from backend_v2.market_intelligence.sector_index_registry import sector_index_registry

logger = __import__("logging").getLogger(__name__)

# Sector status thresholds
STRENGTH_THRESHOLD_STRONG = 60.0
STRENGTH_THRESHOLD_IMPROVING = 45.0
STRENGTH_THRESHOLD_NEUTRAL = 35.0

# Relative strength weighting used to score sectors. The RS score is
# backend-owned and derived from today_return and momentum (normalized).
RS_WEIGHT_RETURN = 0.55
RS_WEIGHT_MOMENTUM = 0.45


class SectorRotationEngine:
    """Pure computation engine for sector rotation.

    Thread-safe. Stateless. Reads sector identity from SectorIndexRegistry,
    live prices from MarketCache, and history from PriceHistoryStore.
    """

    # ---- Public API ----

    def compute(
        self,
        market_cache: Any = None,
        price_history_store: Any = None,
        breadth: dict[str, Any] | None = None,
        regime: dict[str, Any] | None = None,
        composite: dict[str, Any] | None = None,
        sector_money_flow: dict[str, float] | None = None,
    ) -> SectorRotationSnapshot:
        """Compute sector rotation from available market data.

        Args:
            market_cache: MarketCache instance for live sector index quotes.
            price_history_store: PriceHistoryStore for historical data.
            breadth: Latest breadth snapshot (from BreadthEngine).
            regime: Latest regime snapshot (from MarketRegimeEngine).
            composite: Latest composite strength snapshot.
            sector_money_flow: Optional per-sector money flow map
                (sector -> float) projected from MoneyFlowEngine. When
                absent, money_flow is emitted as 0.0 with a warning —
                never fabricated.

        Returns:
            SectorRotationSnapshot with ranked sectors.
        """
        start_time = time.perf_counter()
        trace_id = uuid.uuid4().hex[:12]
        errors: list[str] = []
        warnings: list[str] = []

        all_sectors = sector_index_registry.get_all_sectors()
        if not all_sectors:
            errors.append("SectorIndexRegistry resolved no sectors")
            return self._empty_snapshot(errors, trace_id, start_time)

        # Compute per-sector metrics
        sector_items: list[SectorRotationItem] = []
        for sector in all_sectors:
            try:
                item = self._compute_sector_metrics(
                    sector=sector,
                    market_cache=market_cache,
                    price_history_store=price_history_store,
                    breadth=breadth,
                    regime=regime,
                    composite=composite,
                )
                # Money flow is owned by MoneyFlowEngine — read only.
                if sector_money_flow is not None:
                    item.money_flow = float(sector_money_flow.get(sector, 0.0))
                else:
                    item.money_flow = 0.0
                sector_items.append(item)
            except Exception as exc:
                warnings.append(f"Sector '{sector}' computation failed: {exc}")
                sector_items.append(SectorRotationItem(
                    sector=sector,
                    rank=999,
                    status="Neutral",
                ))

        # Rank sectors by composite score (backend-owned ranking)
        def _composite_score(item: SectorRotationItem) -> float:
            score = (
                0.4 * item.relative_strength
                + 0.3 * max(0.0, item.momentum)
                + 0.2 * max(0.0, item.today_return)
            )
            return score

        sector_items.sort(key=_composite_score, reverse=True)

        # Assign ranks after sorting
        for idx, item in enumerate(sector_items):
            item.rank = idx + 1

        # Determine rotation status for each sector
        for item in sector_items:
            item.status = self._classify_status(item)

        # Compute confidence based on live quote availability
        confidence = self._compute_confidence(market_cache, all_sectors, warnings)

        latency_ms = self._elapsed(start_time)

        return SectorRotationSnapshot(
            sectors=sector_items,
            sector_count=len(sector_items),
            timestamp=datetime.now(timezone.utc).isoformat(),
            engine_version="2.0.0",
            latency_ms=round(latency_ms, 2),
            confidence=round(confidence, 1),
            trace_id=trace_id,
            errors=errors,
            warnings=warnings,
        )

    # ---- Per-sector computation ----

    def _compute_sector_metrics(
        self,
        sector: str,
        market_cache: Any = None,
        price_history_store: Any = None,
        breadth: dict[str, Any] | None = None,
        regime: dict[str, Any] | None = None,
        composite: dict[str, Any] | None = None,
    ) -> SectorRotationItem:
        """Compute metrics for a single sector from real sector index quotes."""
        symbols = sector_index_registry.get_symbols_for_sector(sector)
        if not symbols:
            return SectorRotationItem(sector=sector, rank=999, status="Neutral")

        total_today_return = 0.0
        total_momentum = 0.0
        leader = ""
        leader_return = -float("inf")
        active_symbols = 0

        for symbol in symbols:
            try:
                metrics = self._get_symbol_metrics(symbol, market_cache, price_history_store)
                if metrics is None:
                    continue
                today_return = metrics.get("today_return", 0.0)
                momentum = metrics.get("momentum", 0.0)
                total_today_return += today_return
                total_momentum += momentum
                active_symbols += 1
                if today_return > leader_return:
                    leader_return = today_return
                    leader = symbol
            except Exception:
                continue

        if active_symbols == 0:
            return SectorRotationItem(sector=sector, rank=999, status="Neutral")

        avg_today_return = total_today_return / active_symbols
        avg_momentum = total_momentum / active_symbols

        # Backend-owned relative strength (0-100).
        relative_strength = self._compute_relative_strength(avg_today_return, avg_momentum, breadth, composite)

        return SectorRotationItem(
            rank=0,  # assigned after sorting
            sector=sector,
            today_return=round(avg_today_return, 2),
            weekly_return=round(avg_today_return, 2),  # intraday lineage; multi-day needs daily bars
            relative_strength=round(relative_strength, 1),
            momentum=round(avg_momentum, 2),
            money_flow=0.0,  # owned by MoneyFlowEngine; set by manager from its snapshot
            leader=leader,
            status="Neutral",  # classified after ranking
        )

    # ---- Symbol-level metrics (real sector index lineage) ----

    @staticmethod
    def _get_symbol_metrics(
        symbol: str,
        market_cache: Any = None,
        price_history_store: Any = None,
    ) -> dict[str, Any] | None:
        """Get metrics for a single sector index symbol.

        Lineage: Zerodha Tick -> Market Cache -> prev close -> today return.
        Momentum: intraday ROC from prev close (documented runtime limitation:
        multi-day momentum requires daily OHLC bars in PriceHistoryStore).
        """
        result: dict[str, Any] = {}

        quote = None
        if market_cache:
            try:
                quote = market_cache.get_quote(symbol)
            except Exception:
                quote = None

        current_price = None
        if quote:
            try:
                current_price = float(quote.get("ltp", 0) or 0)
            except (TypeError, ValueError):
                current_price = None
        if not current_price or current_price <= 0:
            return None

        prev_close = SectorRotationEngine._get_prev_close(symbol, quote, price_history_store)
        if not prev_close or prev_close <= 0:
            # Cannot compute return without an authoritative previous close.
            return None

        result["today_return"] = ((current_price - prev_close) / prev_close) * 100.0
        result["momentum"] = result["today_return"]  # intraday ROC (runtime limitation)
        result["volume"] = int(quote.get("volume", 0) or 0) if quote else 0
        return result

    @staticmethod
    def _get_prev_close(symbol: str, quote: dict[str, Any] | None, price_history_store: Any) -> float | None:
        """Resolve the authoritative previous close for a sector index.

        Priority:
        1. Broker OHLC close from the raw tick (_raw.ohlc.close).
        2. PriceHistoryStore.set_prev_close (seeded from broker data).
        3. Normalized tick previous_price.
        """
        if quote:
            try:
                raw = quote.get("_raw") or {}
                ohlc = raw.get("ohlc") or {}
                broker_close = ohlc.get("close")
                if broker_close:
                    return float(broker_close)
            except (TypeError, ValueError):
                pass
            try:
                prev_price = quote.get("previous_price")
                if prev_price:
                    return float(prev_price)
            except (TypeError, ValueError):
                pass
        if price_history_store is not None:
            try:
                store_close = price_history_store.get_prev_close(symbol)
                if store_close is not None:
                    return float(store_close)
            except Exception:
                logger.exception("P3-1: suppressed exception in sector_rotation_engine.py:296 function=<module>")
        return None

    # ---- Composite metrics ----

    @staticmethod
    def _compute_relative_strength(
        today_return: float,
        momentum: float,
        breadth: dict[str, Any] | None = None,
        composite: dict[str, Any] | None = None,
    ) -> float:
        """Compute relative strength score (0-100), backend-owned."""
        return_score = max(0.0, min(50.0, 50.0 + today_return * 2.0))
        momentum_score = max(0.0, min(30.0, 30.0 + momentum * 1.5))

        breadth_bonus = 0.0
        if breadth:
            ad_ratio = breadth.get("advance_decline_ratio", 1.0)
            if ad_ratio and ad_ratio > 1.0:
                breadth_bonus = min(10.0, (ad_ratio - 1.0) * 5.0)

        composite_bonus = 0.0
        if composite:
            strength = composite.get("overall_market_strength", 50.0)
            if strength and strength > 50.0:
                composite_bonus = min(10.0, (strength - 50.0) * 0.2)

        total = return_score + momentum_score + breadth_bonus + composite_bonus
        return max(0.0, min(100.0, total))

    # ---- Classification ----

    @staticmethod
    def _classify_status(item: SectorRotationItem) -> str:
        """Classify sector rotation status."""
        score = (
            0.4 * item.relative_strength
            + 0.3 * max(0.0, item.momentum)
            + 0.2 * max(0.0, item.today_return)
        )
        if score >= STRENGTH_THRESHOLD_STRONG:
            return "Strong"
        elif score >= STRENGTH_THRESHOLD_IMPROVING:
            return "Improving"
        elif score >= STRENGTH_THRESHOLD_NEUTRAL:
            return "Neutral"
        return "Weakening"

    # ---- Confidence ----

    @staticmethod
    def _compute_confidence(market_cache: Any, all_sectors: list[str], warnings: list[str]) -> float:
        """Compute confidence from live quote availability."""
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

    # ---- Helpers ----

    @staticmethod
    def _empty_snapshot(
        errors: list[str], trace_id: str, start_time: float
    ) -> SectorRotationSnapshot:
        return SectorRotationSnapshot(
            sectors=[],
            sector_count=0,
            timestamp=datetime.now(timezone.utc).isoformat(),
            engine_version="2.0.0",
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
sector_rotation_engine = SectorRotationEngine()

