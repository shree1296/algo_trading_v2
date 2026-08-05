"""Market regime snapshot contract — single owner: MarketRegimeEngine."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, List


@dataclass(slots=True)
class RegimeSnapshot:
    """Authoritative market regime snapshot.

    Single owner: MarketRegimeEngine (Market Intelligence).
    Every field is computed by MarketRegimeEngine. No other component may
    calculate regime, confidence, duration, or supporting evidence.

    Consumers read this contract. They never compute regime.
    """

    # ── Core regime ────────────────────────────────────────────
    regime: str = "Unknown"  # Trending, Range, Volatile, Low Volatility, Breakout, Distribution, Accumulation, Expansion, Compression
    sub_regime: str = ""  # Bullish, Bearish, Neutral (when Trending)
    confidence: float = 0.0  # 0-100
    duration: str = ""  # Human-readable: "2h 15m", "3d"

    # ── Supporting evidence ────────────────────────────────────
    supporting_evidence: List[str] = field(default_factory=list)

    # ── Trend ──────────────────────────────────────────────────
    trend_strength: float = 0.0  # 0-100
    trend_direction: str = "Neutral"  # Up, Down, Neutral

    # ── Volatility ─────────────────────────────────────────────
    volatility: float = 0.0  # ATR-based or VIX-based
    volatility_regime: str = "Normal"  # Low, Normal, High, Extreme

    # ── Momentum ───────────────────────────────────────────────
    momentum: float = 0.0  # Rate of change
    momentum_regime: str = "Neutral"  # Positive, Negative, Neutral

    # ── Regime history ─────────────────────────────────────────
    regime_history: List[dict[str, Any]] = field(default_factory=list)  # [{regime, timestamp}]

    # ── Metadata ───────────────────────────────────────────────
    timestamp: str = ""  # ISO 8601
    engine_version: str = "1.0.0"
    latency_ms: float = 0.0
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        """Serialize to dict for EventBus publication."""
        return {
            "regime": self.regime,
            "sub_regime": self.sub_regime,
            "confidence": self.confidence,
            "duration": self.duration,
            "supporting_evidence": list(self.supporting_evidence),
            "trend_strength": self.trend_strength,
            "trend_direction": self.trend_direction,
            "volatility": self.volatility,
            "volatility_regime": self.volatility_regime,
            "momentum": self.momentum,
            "momentum_regime": self.momentum_regime,
            "regime_history": list(self.regime_history),
            "timestamp": self.timestamp,
            "engine_version": self.engine_version,
            "latency_ms": self.latency_ms,
            "errors": list(self.errors),
            "warnings": list(self.warnings),
        }
