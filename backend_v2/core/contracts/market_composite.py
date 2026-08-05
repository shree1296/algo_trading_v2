"""Market composite strength snapshot — single owner: CompositeStrengthEngine.

This contract aggregates signals from BreadthEngine, MarketRegimeEngine,
and VIX/volatility data into a unified market strength composite.

Single owner: CompositeStrengthEngine (Market Intelligence).
Every field is computed by CompositeStrengthEngine. No other component may
calculate overall strength, composite strength, or market sentiment score.

Consumers read this contract. They never compute strength.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, List


@dataclass(slots=True)
class CompositeStrengthSnapshot:
    """Authoritative composite strength snapshot.

    Single owner: CompositeStrengthEngine (Market Intelligence).
    Aggregates breadth, regime, trend, volatility, and momentum into
    a unified market strength signal consumed by downstream widgets.
    """

    # ── Component strengths (0-100) ────────────────────────────
    overall_market_strength: float = 50.0  # Primary overall strength signal
    trend_strength: float = 50.0  # Trend component (0-100)
    momentum_score: float = 50.0  # Momentum component (0-100)
    breadth_strength: float = 50.0  # Breadth participation component (0-100)
    volatility_strength: float = 50.0  # Volatility component (inverted, 0-100)
    market_sentiment_score: float = 50.0  # Sentiment score (0-100)

    # ── Composite ──────────────────────────────────────────────
    composite_strength: float = 50.0  # Weighted composite of all components (0-100)
    confidence: float = 50.0  # Confidence in the composite score (0-100)

    # ── Classification ─────────────────────────────────────────
    strength_label: str = "Neutral"  # Strong, Moderate, Weak, Neutral
    sentiment_label: str = "Neutral"  # Bullish, Bearish, Neutral

    # ── Component breakdown ────────────────────────────────────
    component_breakdown: dict[str, float] = field(default_factory=dict)
    regime_contribution: float = 0.0
    breadth_contribution: float = 0.0
    momentum_contribution: float = 0.0
    volatility_contribution: float = 0.0

    # ── Metadata ───────────────────────────────────────────────
    timestamp: str = ""
    engine_version: str = "1.0.0"
    latency_ms: float = 0.0
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        """Serialize to dict for EventBus publication."""
        return {
            "overall_market_strength": self.overall_market_strength,
            "trend_strength": self.trend_strength,
            "momentum_score": self.momentum_score,
            "breadth_strength": self.breadth_strength,
            "volatility_strength": self.volatility_strength,
            "market_sentiment_score": self.market_sentiment_score,
            "composite_strength": self.composite_strength,
            "confidence": self.confidence,
            "strength_label": self.strength_label,
            "sentiment_label": self.sentiment_label,
            "component_breakdown": dict(self.component_breakdown),
            "regime_contribution": self.regime_contribution,
            "breadth_contribution": self.breadth_contribution,
            "momentum_contribution": self.momentum_contribution,
            "volatility_contribution": self.volatility_contribution,
            "timestamp": self.timestamp,
            "engine_version": self.engine_version,
            "latency_ms": self.latency_ms,
            "errors": list(self.errors),
            "warnings": list(self.warnings),
        }
