"""Market summary KPI contract — single owner: MarketIntelligenceService.

This is a projection contract assembled by MarketIntelligenceService from
authoritative engine outputs. No fields are calculated by the service itself.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(slots=True)
class MarketSummarySnapshot:
    """Authoritative market summary KPI snapshot.

    Single owner: MarketIntelligenceService (projection only).
    Every field originates from an authoritative backend engine.
    MarketIntelligenceService only reads and assembles.
    """

    nifty: float | None = None
    banknifty: float | None = None
    vix: float | None = None
    advance_decline: dict[str, Any] | None = None  # {advancers, decliners, ratio}
    market_regime: str = "Unknown"
    money_flow: float | None = None
    overall_strength: float | None = None  # 0-100
    market_sentiment: str = "Neutral"

    # Metadata
    timestamp: str = ""
    data_source: str = "none"
    feed_status: str = "OFFLINE"
    errors: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "nifty": self.nifty,
            "banknifty": self.banknifty,
            "vix": self.vix,
            "advanceDecline": self.advance_decline,
            "marketRegime": self.market_regime,
            "moneyFlow": self.money_flow,
            "overallStrength": self.overall_strength,
            "marketSentiment": self.market_sentiment,
            "timestamp": self.timestamp,
            "dataSource": self.data_source,
            "feedStatus": self.feed_status,
            "errors": list(self.errors),
        }
