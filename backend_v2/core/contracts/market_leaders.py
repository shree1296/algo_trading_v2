"""Market leaders snapshot contract — single owner: MarketLeadersEngine.

MarketLeadersEngine owns:
- top gainers
- top losers
- volume leaders
- OI leaders
- 52-week high / low leaders (consumes PriceHistoryStore tracking)
- strong breakout / weak breakdown lists (projection of authoritative
  scanner/signal-layer breakout results when available; NEVER invented)

Ranking is assigned by the engine — consumers must NOT re-rank.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(slots=True)
class LeaderRow:
    """Single leader row produced by MarketLeadersEngine."""

    symbol: str = ""
    price: float = 0.0
    volume: float = 0.0
    change: float = 0.0
    oi: float | None = None
    rank: int = 0

    def to_dict(self) -> dict[str, Any]:
        return {
            "symbol": self.symbol,
            "price": self.price,
            "volume": self.volume,
            "change": self.change,
            "oi": self.oi,
            "rank": self.rank,
        }


@dataclass(slots=True)
class MarketLeadersSnapshot:
    """Authoritative market leaders snapshot.

    Single owner: MarketLeadersEngine (Market Intelligence).
    Every ranking is computed by MarketLeadersEngine. No other component may
    rank gainers, losers, volume leaders, or OI leaders.
    """

    highs_52w: list[LeaderRow] = field(default_factory=list)
    lows_52w: list[LeaderRow] = field(default_factory=list)
    intraday_highs: list[LeaderRow] = field(default_factory=list)
    intraday_lows: list[LeaderRow] = field(default_factory=list)
    strong_breakouts: list[LeaderRow] = field(default_factory=list)
    weak_breakdowns: list[LeaderRow] = field(default_factory=list)

    timestamp: str = ""
    engine_version: str = "1.0.0"
    latency_ms: float = 0.0
    confidence: float = 0.0
    trace_id: str = ""
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "highs_52w": [r.to_dict() for r in self.highs_52w],
            "lows_52w": [r.to_dict() for r in self.lows_52w],
            "intraday_highs": [r.to_dict() for r in self.intraday_highs],
            "intraday_lows": [r.to_dict() for r in self.intraday_lows],
            "strong_breakouts": [r.to_dict() for r in self.strong_breakouts],
            "weak_breakdowns": [r.to_dict() for r in self.weak_breakdowns],
            "timestamp": self.timestamp,
            "engine_version": self.engine_version,
            "latency_ms": self.latency_ms,
            "confidence": self.confidence,
            "trace_id": self.trace_id,
            "errors": list(self.errors),
            "warnings": list(self.warnings),
        }

