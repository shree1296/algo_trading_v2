"""SectorRotationSnapshot contract — single owner: SectorRotationEngine."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(slots=True)
class SectorRotationItem:
    """Single sector rotation entry produced by SectorRotationEngine.

    Single owner: SectorRotationEngine.
    Rank is assigned by the engine — consumers must NOT re-rank.
    """
    rank: int = 0
    sector: str = ""
    today_return: float = 0.0
    weekly_return: float = 0.0
    relative_strength: float = 0.0
    momentum: float = 0.0
    money_flow: float = 0.0
    leader: str = ""
    status: str = "Neutral"  # Strong, Improving, Neutral, Weakening

    def to_dict(self) -> dict[str, Any]:
        return {
            "rank": self.rank,
            "sector": self.sector,
            "today_return": self.today_return,
            "weekly_return": self.weekly_return,
            "relative_strength": self.relative_strength,
            "momentum": self.momentum,
            "money_flow": self.money_flow,
            "leader": self.leader,
            "status": self.status,
        }


@dataclass(slots=True)
class SectorRotationSnapshot:
    """Authoritative sector rotation snapshot produced by SectorRotationEngine.

    Single owner: SectorRotationEngine.
    Every field is computed by SectorRotationEngine. No other component may
    calculate sector ranking, momentum, strength, or status.

    Consumers read this contract. They never compute sector rotation.
    """
    sectors: list[SectorRotationItem] = field(default_factory=list)
    sector_count: int = 0
    timestamp: str = ""
    engine_version: str = "1.0.0"
    latency_ms: float = 0.0
    confidence: float = 0.0
    trace_id: str = ""
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "sectors": [s.to_dict() for s in self.sectors],
            "sector_count": self.sector_count,
            "timestamp": self.timestamp,
            "engine_version": self.engine_version,
            "latency_ms": self.latency_ms,
            "confidence": self.confidence,
            "trace_id": self.trace_id,
            "errors": list(self.errors),
            "warnings": list(self.warnings),
        }
