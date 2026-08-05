"""Market heatmap snapshot contract — single owner: HeatmapEngine.

HeatmapEngine is a PROJECTION engine. It does NOT compute market analytics.
It projects downstream engine outputs (CompositeStrengthEngine,
SectorRotationEngine, RelativeStrengthEngine, MoneyFlowEngine) and live
sector index quotes into heatmap rendering cells.

HeatmapEngine owns ONLY:
- heatmap cell projection (which symbols become cells)
- normalized intensity
- semantic color (backend-supplied hex)
- display weight (normalized for rendering)
- strength projection (0-100, derived from authoritative owners)

market_cap is a RUNTIME LIMITATION — sector index market cap requires
shares-outstanding data not present in the Zerodha feed. Emitted as
machine-readable runtime-limitation metadata. Never fabricated.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(slots=True)
class RuntimeLimitation:
    """Machine-readable runtime limitation metadata (self-describing API)."""

    status: str = "runtime_unavailable"
    reason: str = "No authoritative backend source"

    def to_dict(self) -> dict[str, Any]:
        return {"status": self.status, "reason": self.reason}


@dataclass(slots=True)
class HeatmapCell:
    """Single heatmap cell projected by HeatmapEngine.

    color and intensity are backend-supplied rendering values. The
    frontend renders them verbatim — it never computes colors.
    """

    symbol: str = ""
    sector: str = ""
    market_cap: float | None = None
    market_cap_limitation: RuntimeLimitation = field(default_factory=RuntimeLimitation)
    daily_change: float = 0.0
    volume: float = 0.0
    color: str = "#1E293B"      # backend-supplied semantic hex color
    weight: float = 0.0          # normalized display weight (0-1)
    strength: float = 0.0        # strength projection (0-100)
    intensity: float = 0.0       # normalized color intensity (0-1)

    def to_dict(self) -> dict[str, Any]:
        return {
            "symbol": self.symbol,
            "sector": self.sector,
            "market_cap": self.market_cap,
            "market_cap_limitation": self.market_cap_limitation.to_dict(),
            "daily_change": self.daily_change,
            "volume": self.volume,
            "color": self.color,
            "weight": self.weight,
            "strength": self.strength,
            "intensity": self.intensity,
        }


@dataclass(slots=True)
class HeatmapSnapshot:
    """Authoritative heatmap snapshot.

    Single owner: HeatmapEngine (Market Intelligence).
    Every cell's rendering values (color, intensity, weight, strength) are
    computed by HeatmapEngine. No other component may calculate heatmap
    colors, weights, or intensity.
    """

    cells: list[HeatmapCell] = field(default_factory=list)
    cell_count: int = 0
    timestamp: str = ""
    engine_version: str = "1.0.0"
    latency_ms: float = 0.0
    confidence: float = 0.0
    trace_id: str = ""
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "cells": [c.to_dict() for c in self.cells],
            "cell_count": self.cell_count,
            "timestamp": self.timestamp,
            "engine_version": self.engine_version,
            "latency_ms": self.latency_ms,
            "confidence": self.confidence,
            "trace_id": self.trace_id,
            "errors": list(self.errors),
            "warnings": list(self.warnings),
        }

