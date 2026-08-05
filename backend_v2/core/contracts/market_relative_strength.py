"""Relative strength snapshot contract — single owner: RelativeStrengthEngine."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(slots=True)
class RelativeStrengthItem:
    """Single relative-strength entry produced by RelativeStrengthEngine.

    Single owner: RelativeStrengthEngine.
    Rank is assigned by the engine — consumers must NOT re-rank.
    """

    rank: int = 0
    industry: str = ""          # sector/industry display name (from SectorIndexRegistry)
    strength: float = 0.0       # relative strength score (0-100)
    momentum: float = 0.0       # normalized momentum score (0-100)
    volume: float = 0.0         # index volume (real ticks)
    trend: str = "Sideways"     # Up / Down / Sideways
    leadership: float = 0.0     # leadership score (0-100)
    score: float = 0.0          # composite score (0-100)

    def to_dict(self) -> dict[str, Any]:
        return {
            "rank": self.rank,
            "industry": self.industry,
            "strength": self.strength,
            "momentum": self.momentum,
            "volume": self.volume,
            "trend": self.trend,
            "leadership": self.leadership,
            "score": self.score,
        }


@dataclass(slots=True)
class RelativeStrengthSnapshot:
    """Authoritative relative strength snapshot.

    Single owner: RelativeStrengthEngine.
    Every field is computed by RelativeStrengthEngine. No other component may
    calculate relative strength, ranking, or leadership.
    """

    items: list[RelativeStrengthItem] = field(default_factory=list)
    item_count: int = 0
    timestamp: str = ""
    engine_version: str = "1.0.0"
    latency_ms: float = 0.0
    confidence: float = 0.0
    trace_id: str = ""
    benchmark: str = "NIFTY"
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "items": [i.to_dict() for i in self.items],
            "item_count": self.item_count,
            "timestamp": self.timestamp,
            "engine_version": self.engine_version,
            "latency_ms": self.latency_ms,
            "confidence": self.confidence,
            "trace_id": self.trace_id,
            "benchmark": self.benchmark,
            "errors": list(self.errors),
            "warnings": list(self.warnings),
        }

