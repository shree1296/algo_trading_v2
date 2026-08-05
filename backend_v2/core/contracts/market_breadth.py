"""Market breadth snapshot contract — single owner: BreadthEngine."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(slots=True)
class MarketBreadthSnapshot:
    """Authoritative breadth snapshot produced by BreadthEngine.

    Single owner: BreadthEngine (Market Intelligence).
    Every field is computed by BreadthEngine. No other component may
    calculate advancers, decliners, EMA crosses, or any breadth metric.

    Consumers read this contract. They never compute breadth.
    """

    # ── Core breadth ───────────────────────────────────────────
    advancers: int = 0
    decliners: int = 0
    advance_decline_ratio: float = 0.0
    total_universe: int = 0

    # ── 52-week highs/lows ─────────────────────────────────────
    new_highs_52w: int = 0
    new_lows_52w: int = 0

    # ── EMA crosses ────────────────────────────────────────────
    above_20_ema: int = 0
    above_50_ema: int = 0
    above_200_ema: int = 0

    # ── Gap detection ──────────────────────────────────────────
    gap_up: int = 0
    gap_down: int = 0

    # ── Composite ──────────────────────────────────────────────
    breadth_score: float = 0.0  # 0-100

    # ── Volume ─────────────────────────────────────────────────
    average_volume: float = 0.0

    # ── Metadata ───────────────────────────────────────────────
    timestamp: str = ""  # ISO 8601
    engine_version: str = "1.0.0"
    latency_ms: float = 0.0
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        """Serialize to dict for EventBus publication."""
        return {
            "advancers": self.advancers,
            "decliners": self.decliners,
            "advance_decline_ratio": self.advance_decline_ratio,
            "total_universe": self.total_universe,
            "new_highs_52w": self.new_highs_52w,
            "new_lows_52w": self.new_lows_52w,
            "above_20_ema": self.above_20_ema,
            "above_50_ema": self.above_50_ema,
            "above_200_ema": self.above_200_ema,
            "gap_up": self.gap_up,
            "gap_down": self.gap_down,
            "breadth_score": self.breadth_score,
            "average_volume": self.average_volume,
            "timestamp": self.timestamp,
            "engine_version": self.engine_version,
            "latency_ms": self.latency_ms,
            "errors": list(self.errors),
            "warnings": list(self.warnings),
        }
