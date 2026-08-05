"""Industry ranking snapshot contract — single owner: IndustryRankingEngine."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(slots=True)
class IndustryRankingItem:
    """Single industry ranking entry produced by IndustryRankingEngine.

    Single owner: IndustryRankingEngine.
    Rank is assigned by the engine — consumers must NOT re-rank.

    market_cap is a RUNTIME LIMITATION: sector index market cap requires
    shares-outstanding data not present in the Zerodha feed. Emitted as
    ``None``. The engine never fabricates it.
    """

    industry: str = ""
    market_cap: float | None = None  # RUNTIME LIMITATION — no shares data
    daily_percent: float = 0.0
    weekly_percent: float = 0.0
    monthly_percent: float = 0.0
    rs: float = 0.0                  # relative strength score (0-100)
    momentum: float = 0.0            # momentum score (0-100)
    breadth: float = 0.0             # sector breadth score (0-100)
    money_flow: float = 0.0          # sector money flow (signed notional)
    trend: str = "Sideways"          # Up / Down / Sideways
    rating: str = "C"                # A / B / C / D / E (backend-owned)

    def to_dict(self) -> dict[str, Any]:
        return {
            "industry": self.industry,
            "market_cap": self.market_cap,
            "daily_percent": self.daily_percent,
            "weekly_percent": self.weekly_percent,
            "monthly_percent": self.monthly_percent,
            "rs": self.rs,
            "momentum": self.momentum,
            "breadth": self.breadth,
            "money_flow": self.money_flow,
            "trend": self.trend,
            "rating": self.rating,
        }


@dataclass(slots=True)
class IndustryRankingSnapshot:
    """Authoritative industry ranking snapshot.

    Single owner: IndustryRankingEngine.
    Every field is computed by IndustryRankingEngine. No other component may
    calculate industry ranking, strength, momentum, or rating.
    """

    items: list[IndustryRankingItem] = field(default_factory=list)
    item_count: int = 0
    timestamp: str = ""
    engine_version: str = "1.0.0"
    latency_ms: float = 0.0
    confidence: float = 0.0
    trace_id: str = ""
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
            "errors": list(self.errors),
            "warnings": list(self.warnings),
        }

