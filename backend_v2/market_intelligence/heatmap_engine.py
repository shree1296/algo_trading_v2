"""HeatmapEngine — single owner of heatmap rendering projection.

This is a PROJECTION engine, NOT an analytics engine. It does NOT compute:
- sector strength          (owned by CompositeStrengthEngine / SectorRotationEngine)
- sector score / ranking   (owned by SectorRotationEngine)
- momentum                 (owned by SectorRotationEngine / RelativeStrengthEngine)
- money flow               (owned by MoneyFlowEngine)
- daily change             (real tick lineage from Market Cache / previous close)

HeatmapEngine owns ONLY:
- heatmap cell projection (which sector index symbols become cells)
- normalized intensity
- semantic color (backend-supplied hex, rendered verbatim by frontend)
- display weight (normalized for rendering)
- strength projection (a passthrough of authoritative owner scores, scaled 0-100)

market_cap is a RUNTIME LIMITATION (no shares-outstanding data source) and is
emitted as machine-readable limitation metadata — never fabricated.
"""

from __future__ import annotations

import time
import uuid
from datetime import datetime, timezone
from typing import Any

from backend_v2.core.contracts.market_heatmap import (
    HeatmapSnapshot,
    HeatmapCell,
    RuntimeLimitation,
)
from backend_v2.market_intelligence.sector_index_registry import sector_index_registry

logger = __import__("logging").getLogger(__name__)

# Semantic color thresholds (backend-owned palette)
GREEN_UP = "#22C55E"
RED_DOWN = "#EF4444"
NEUTRAL = "#1E293B"

# Max daily change magnitude for intensity normalization (5% = full saturation)
INTENSITY_SCALE = 5.0


class HeatmapEngine:
    """Pure projection engine for the market heatmap.

    Thread-safe. Stateless. Reads sector identity from SectorIndexRegistry,
    live prices from MarketCache, and downstream engine snapshots.
    """

    # ---- Public API ----

    def compute(
        self,
        market_cache: Any = None,
        sector_rotation: dict[str, Any] | None = None,
        relative_strength: dict[str, Any] | None = None,
        composite: dict[str, Any] | None = None,
        money_flow: dict[str, Any] | None = None,
    ) -> HeatmapSnapshot:
        """Project heatmap cells from authoritative engine outputs.

        Args:
            market_cache: MarketCache instance for live sector index quotes.
            sector_rotation: SectorRotationEngine snapshot (strength context).
            relative_strength: RelativeStrengthEngine snapshot (RS context).
            composite: CompositeStrengthEngine snapshot (regime/breadth context).
            money_flow: MoneyFlowEngine snapshot (flow context).

        Returns:
            HeatmapSnapshot with backend-owned rendering values.
        """
        start_time = time.perf_counter()
        trace_id = uuid.uuid4().hex[:12]
        errors: list[str] = []
        warnings: list[str] = []

        # Build downstream lookup maps (projection only)
        rotation_map: dict[str, dict[str, Any]] = {}
        if sector_rotation:
            for s in sector_rotation.get("sectors", []):
                rotation_map[s.get("sector", "")] = s

        rs_map: dict[str, dict[str, Any]] = {}
        if relative_strength:
            for item in relative_strength.get("items", []):
                rs_map[item.get("industry", "")] = item

        flow_map: dict[str, float] = {}
        if money_flow:
            for sf in money_flow.get("sector_flow", []):
                flow_map[sf.get("sector", "")] = float(sf.get("flow", 0.0))

        all_sectors = sector_index_registry.get_all_sectors()
        if not all_sectors:
            errors.append("SectorIndexRegistry resolved no sectors")
            return self._empty_snapshot(errors, trace_id, start_time)

        cells: list[HeatmapCell] = []
        for sector in all_sectors:
            canonical = sector_index_registry.get_canonical_symbol_for_sector(sector)
            if not canonical:
                continue
            try:
                cell = self._project_cell(
                    sector=sector,
                    canonical_symbol=canonical,
                    market_cache=market_cache,
                    rotation=rotation_map.get(sector),
                    rs=rs_map.get(sector),
                    composite=composite,
                    flow=flow_map.get(sector, 0.0),
                )
                if cell is None:
                    continue
                cells.append(cell)
            except Exception as exc:
                warnings.append(f"Heatmap cell for sector '{sector}' failed: {exc}")

        # Backend-owned display weight: normalize by max |daily_change|
        max_change = max((abs(c.daily_change) for c in cells), default=0.0)
        for cell in cells:
            cell.weight = min(1.0, abs(cell.daily_change) / max_change) if max_change > 0 else 0.0

        # Backend-owned confidence (share of sectors with a live cell)
        confidence = min(100.0, 30.0 + (len(cells) / len(all_sectors)) * 70.0)

        latency_ms = self._elapsed(start_time)

        return HeatmapSnapshot(
            cells=cells,
            cell_count=len(cells),
            timestamp=datetime.now(timezone.utc).isoformat(),
            engine_version="1.0.0",
            latency_ms=round(latency_ms, 2),
            confidence=round(confidence, 1),
            trace_id=trace_id,
            errors=errors,
            warnings=warnings,
        )

    # ---- Cell projection ----

    @staticmethod
    def _project_cell(
        sector: str,
        canonical_symbol: str,
        market_cache: Any,
        rotation: dict[str, Any] | None,
        rs: dict[str, Any] | None,
        composite: dict[str, Any] | None,
        flow: float,
    ) -> HeatmapCell | None:
        """Project a single heatmap cell from live quote + downstream snapshots.

        daily_change comes from the real Zerodha tick lineage (ltp vs
        previous close). It is NOT recomputed by this engine.
        """
        quote = None
        if market_cache:
            try:
                quote = market_cache.get_quote(canonical_symbol)
            except Exception:
                quote = None

        ltp = None
        if quote:
            try:
                ltp = float(quote.get("ltp", 0) or 0)
            except (TypeError, ValueError):
                ltp = None

        if not ltp or ltp <= 0:
            return None

        prev_close = HeatmapEngine._resolve_prev_close(canonical_symbol, quote)
        if not prev_close or prev_close <= 0:
            return None

        daily_change = ((ltp - prev_close) / prev_close) * 100.0

        # Strength: passthrough of authoritative owner scores (projection only)
        strength = 50.0
        if rotation:
            strength = float(rotation.get("relative_strength", 50.0))
        elif rs:
            strength = float(rs.get("strength", 50.0))

        # Intensity: normalized |daily_change|
        intensity = min(1.0, abs(daily_change) / INTENSITY_SCALE)

        # Semantic color (backend-owned)
        color = HeatmapEngine._semantic_color(daily_change, intensity)

        volume = float(quote.get("volume", 0) or 0)

        return HeatmapCell(
            symbol=canonical_symbol,
            sector=sector,
            market_cap=None,  # RUNTIME LIMITATION
            market_cap_limitation=RuntimeLimitation(),
            daily_change=round(daily_change, 2),
            volume=round(volume, 2),
            color=color,
            weight=0.0,  # normalized after all cells projected
            strength=round(strength, 1),
            intensity=round(intensity, 3),
        )

    @staticmethod
    def _resolve_prev_close(symbol: str, quote: dict[str, Any]) -> float | None:
        """Resolve authoritative previous close from the real tick lineage."""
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
        return None

    @staticmethod
    def _semantic_color(daily_change: float, intensity: float) -> str:
        """Backend-owned semantic color.

        Intensity maps the change magnitude to a blended hex derived from
        the base palette. The frontend renders this verbatim.
        """
        if daily_change >= 0:
            # Positive: green, blended by intensity
            base_r, base_g = 34, 197
            r = max(20, round(base_r + (44 - base_r) * (1 - intensity)))
            g = max(140, round(base_g + (88 - base_g) * (1 - intensity)))
            return f"#%02X%02X%02X" % (r, g, 94)
        else:
            # Negative: red, blended by intensity
            r = min(239, round(239 - (239 - 180) * (1 - intensity)))
            g = 68
            return f"#%02X%02X%02X" % (r, g, 68)

    @staticmethod
    def _empty_snapshot(errors: list[str], trace_id: str, start_time: float) -> HeatmapSnapshot:
        return HeatmapSnapshot(
            cells=[],
            cell_count=0,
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
heatmap_engine = HeatmapEngine()

