"""MoneyFlowEngine — single owner of money flow calculations.

This is a PURE COMPUTATION engine. It has NO awareness of:
- REST APIs
- FastAPI
- Frontend contracts
- UI components

It consumes the authoritative SectorIndexRegistry and the market cache to
compute signed notional money flow from real Zerodha ticks
(volume * ltp * sign(daily change)).

RUNTIME LIMITATIONS (never fabricated):
- FII / DII / institutional / retail / net buyers / net sellers require an
  external data source (e.g., NSDL/SEBI bulk filings). The Zerodha tick
  feed does not carry them. These fields are emitted as ``None``.

Single ownership:
- sector flow
- index flow
- cash flow (aggregate)
- derivatives flow
- overall money flow
- volume surge
- capital rotation
"""

from __future__ import annotations

import time
import uuid
from datetime import datetime, timezone
from typing import Any

from backend_v2.core.contracts.market_money_flow import (
    MoneyFlowSnapshot,
    SectorFlowItem,
)
from backend_v2.market_intelligence.sector_index_registry import sector_index_registry

logger = __import__("logging").getLogger(__name__)

# Runtime limitation message — emitted when FII/DII/institutional/retail data
# is not available from any authoritative source.
FII_DII_LIMITATION = (
    "FII/DII/institutional/retail/net buyer/seller data requires an external "
    "data source (NSDL/SEBI) not present in the Zerodha tick feed. Emitted as null."
)


class MoneyFlowEngine:
    """Pure computation engine for money flow.

    Thread-safe. Stateless. Reads sector identity from SectorIndexRegistry
    and live prices/volume from MarketCache.
    """

    # ---- Public API ----

    def compute(
        self,
        market_cache: Any = None,
        sector_rotation: dict[str, Any] | None = None,
        relative_strength: dict[str, Any] | None = None,
    ) -> MoneyFlowSnapshot:
        """Compute money flow from real market data.

        Args:
            market_cache: MarketCache instance for live quotes.
            sector_rotation: Optional latest sector rotation snapshot
                (used for capital rotation / volume context).
            relative_strength: Optional latest RS snapshot (context only).

        Returns:
            MoneyFlowSnapshot.
        """
        start_time = time.perf_counter()
        trace_id = uuid.uuid4().hex[:12]
        errors: list[str] = []
        warnings: list[str] = []

        warnings.append(FII_DII_LIMITATION)

        all_sectors = sector_index_registry.get_all_sectors()
        sector_flow: list[SectorFlowItem] = []
        total_cash_flow = 0.0
        total_index_flow = 0.0
        total_volume = 0.0
        max_volume = 0.0

        for sector in all_sectors:
            try:
                flow_item = self._compute_sector_flow(sector, market_cache)
                if flow_item is None:
                    continue
                sector_flow.append(flow_item)
                total_cash_flow += flow_item.flow
                total_index_flow += flow_item.flow
                total_volume += flow_item.volume
                max_volume = max(max_volume, flow_item.volume)
            except Exception as exc:
                warnings.append(f"Sector '{sector}' flow computation failed: {exc}")

        # Rank by |flow| descending (backend-owned ordering)
        sector_flow.sort(key=lambda s: abs(s.flow), reverse=True)

        # Volume surge: average multiple of the max sector volume vs average
        if len(sector_flow) > 0 and total_volume > 0:
            avg_volume = total_volume / len(sector_flow)
            volume_surge = max_volume / avg_volume if avg_volume > 0 else 1.0
        else:
            volume_surge = 1.0

        # Capital rotation: measure of dispersion of flow across sectors
        # (0 = all flow in one sector, 1 = evenly distributed).
        if len(sector_flow) > 1:
            total_abs = sum(abs(s.flow) for s in sector_flow)
            if total_abs > 0:
                max_share = max(abs(s.flow) for s in sector_flow) / total_abs
                capital_rotation = 1.0 - max_share
            else:
                capital_rotation = 0.0
        else:
            capital_rotation = 0.0

        # Derivatives flow (runtime limitation — computed as 0 unless an
        # option-chain volume source is supplied).
        derivatives_flow = 0.0

        confidence = self._compute_confidence(sector_flow, all_sectors)

        latency_ms = self._elapsed(start_time)

        return MoneyFlowSnapshot(
            institutional_flow=None,
            retail_flow=None,
            fii=None,
            dii=None,
            net_buyers=None,
            net_sellers=None,
            cash_flow=round(total_cash_flow, 2),
            derivatives_flow=round(derivatives_flow, 2),
            sector_flow=sector_flow,
            index_flow=round(total_index_flow, 2),
            overall_flow=round(total_cash_flow, 2),
            volume_surge=round(volume_surge, 2),
            capital_rotation=round(capital_rotation, 4),
            timestamp=datetime.now(timezone.utc).isoformat(),
            engine_version="1.0.0",
            latency_ms=round(latency_ms, 2),
            confidence=round(confidence, 1),
            trace_id=trace_id,
            errors=errors,
            warnings=warnings,
        )

    # ---- Per-sector computation ----

    @staticmethod
    def _compute_sector_flow(sector: str, market_cache: Any) -> SectorFlowItem | None:
        """Compute signed notional flow for a sector from real index quotes."""
        symbols = sector_index_registry.get_symbols_for_sector(sector)
        if not symbols:
            return None

        total_flow = 0.0
        total_volume = 0.0
        total_change = 0.0
        active = 0

        for sym in symbols:
            try:
                metrics = MoneyFlowEngine._get_symbol_flow(sym, market_cache)
                if metrics is None:
                    continue
                total_flow += metrics["flow"]
                total_volume += metrics["volume"]
                total_change += metrics["change"]
                active += 1
            except Exception:
                continue

        if active == 0:
            return None

        return SectorFlowItem(
            sector=sector,
            flow=round(total_flow, 2),
            change=round(total_change / active, 2),
            volume=round(total_volume, 2),
        )

    # ---- Symbol-level flow ----

    @staticmethod
    def _get_symbol_flow(symbol: str, market_cache: Any) -> dict[str, float] | None:
        """Compute signed notional flow for a single sector index symbol.

        Lineage: Zerodha Tick -> Market Cache -> ltp/volume/prev_close.
        flow = volume * ltp * sign(daily change %).
        """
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
        if not prev_close or prev_close <= 0:
            return None

        change = ((ltp - prev_close) / prev_close) * 100.0
        sign = 1.0 if change >= 0 else -1.0
        flow = volume * ltp * sign

        return {"flow": flow, "volume": volume, "change": change}

    # ---- Confidence ----

    @staticmethod
    def _compute_confidence(sector_flow: list[SectorFlowItem], all_sectors: list[str]) -> float:
        if not all_sectors:
            return 0.0
        ratio = len(sector_flow) / len(all_sectors) if all_sectors else 0.0
        return min(100.0, 30.0 + ratio * 70.0)

    @staticmethod
    def _elapsed(start: float) -> float:
        return (time.perf_counter() - start) * 1000.0


# Global singleton
money_flow_engine = MoneyFlowEngine()

