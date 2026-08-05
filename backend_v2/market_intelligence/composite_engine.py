"""CompositeStrengthEngine - single owner of overall market strength.

This is a PURE COMPUTATION engine. It has NO awareness of:
- REST APIs
- FastAPI
- Frontend contracts
- UI components

It consumes BreadthEngine and MarketRegimeEngine outputs and computes
a unified market strength composite.

Single ownership:
- overall_market_strength (0-100)
- trend_strength (0-100)
- momentum_score (0-100)
- breadth_strength (0-100)
- volatility_strength (0-100)
- market_sentiment_score (0-100)
- composite_strength (0-100)
- confidence (0-100)
- strength_label, sentiment_label
"""

from __future__ import annotations

import math
import time
from datetime import datetime, timezone
from typing import Any

from backend_v2.core.contracts.market_composite import CompositeStrengthSnapshot

logger = __import__("logging").getLogger(__name__)

# Weight configuration for composite calculation
# These weights determine how each component contributes to the composite
WEIGHT_TREND = 0.30
WEIGHT_BREADTH = 0.25
WEIGHT_MOMENTUM = 0.20
WEIGHT_VOLATILITY = 0.15
WEIGHT_SENTIMENT = 0.10


class CompositeStrengthEngine:
    """Pure computation engine for market composite strength.

    Thread-safe. Stateless. Consumes breadth and regime snapshots.
    """

    # ---- Public API ----

    def compute(
        self,
        breadth: dict[str, Any] | None = None,
        regime: dict[str, Any] | None = None,
        vix: float | None = None,
    ) -> CompositeStrengthSnapshot:
        """Compute composite market strength from available signals.

        Args:
            breadth: Breadth snapshot dict from BreadthEngine
            regime: Regime snapshot dict from MarketRegimeEngine
            vix: Current VIX value

        Returns:
            CompositeStrengthSnapshot with all fields populated
        """
        start_time = time.perf_counter()
        errors: list[str] = []
        warnings: list[str] = []

        # Compute component strengths
        trend_strength, trend_warnings = self._compute_trend_strength(regime)
        warnings.extend(trend_warnings)

        momentum_score, momentum_warnings = self._compute_momentum_score(regime)
        warnings.extend(momentum_warnings)

        breadth_strength, breadth_warnings = self._compute_breadth_strength(breadth)
        warnings.extend(breadth_warnings)

        volatility_strength, vol_warnings = self._compute_volatility_strength(regime, vix)
        warnings.extend(vol_warnings)

        market_sentiment_score, sent_warnings = self._compute_sentiment_score(regime)
        warnings.extend(sent_warnings)

        # Compute composite
        composite_strength = (
            trend_strength * WEIGHT_TREND
            + breadth_strength * WEIGHT_BREADTH
            + momentum_score * WEIGHT_MOMENTUM
            + volatility_strength * WEIGHT_VOLATILITY
            + market_sentiment_score * WEIGHT_SENTIMENT
        )

        overall_market_strength = composite_strength

        # Confidence: how many signals are available
        available = sum(1 for s in [breadth, regime] if s is not None)
        confidence = 30.0 + (available / 2.0) * 70.0

        # Classify
        strength_label = self._classify_strength(composite_strength)
        sentiment_label = self._classify_sentiment(market_sentiment_score, trend_strength)

        # Component breakdown
        component_breakdown = {
            "trend": round(trend_strength, 1),
            "breadth": round(breadth_strength, 1),
            "momentum": round(momentum_score, 1),
            "volatility": round(volatility_strength, 1),
            "sentiment": round(market_sentiment_score, 1),
        }

        latency_ms = self._elapsed(start_time)

        return CompositeStrengthSnapshot(
            overall_market_strength=round(overall_market_strength, 1),
            trend_strength=round(trend_strength, 1),
            momentum_score=round(momentum_score, 1),
            breadth_strength=round(breadth_strength, 1),
            volatility_strength=round(volatility_strength, 1),
            market_sentiment_score=round(market_sentiment_score, 1),
            composite_strength=round(composite_strength, 1),
            confidence=round(confidence, 1),
            strength_label=strength_label,
            sentiment_label=sentiment_label,
            component_breakdown=component_breakdown,
            regime_contribution=round(trend_strength * WEIGHT_TREND, 1),
            breadth_contribution=round(breadth_strength * WEIGHT_BREADTH, 1),
            momentum_contribution=round(momentum_score * WEIGHT_MOMENTUM, 1),
            volatility_contribution=round(volatility_strength * WEIGHT_VOLATILITY, 1),
            timestamp=datetime.now(timezone.utc).isoformat(),
            engine_version="1.0.0",
            latency_ms=round(latency_ms, 2),
            errors=errors,
            warnings=warnings,
        )

    # ---- Component Computation ----

    @staticmethod
    def _compute_trend_strength(regime: dict[str, Any] | None) -> tuple[float, list[str]]:
        warnings: list[str] = []
        if not regime:
            warnings.append("No regime data available for trend strength")
            return 50.0, warnings
        raw = regime.get("trend_strength", 50.0)
        if raw is None:
            raw = 50.0
        strength = max(0.0, min(100.0, float(raw)))
        return strength, warnings

    @staticmethod
    def _compute_momentum_score(regime: dict[str, Any] | None) -> tuple[float, list[str]]:
        warnings: list[str] = []
        if not regime:
            warnings.append("No regime data available for momentum score")
            return 50.0, warnings
        momentum = regime.get("momentum", 0.0)
        if momentum is None:
            momentum = 0.0
        momentum = float(momentum)
        momentum_clamped = max(-2.0, min(2.0, momentum))
        score = 50.0 + (momentum_clamped / 2.0) * 50.0
        momentum_regime = regime.get("momentum_regime", "Neutral")
        if momentum_regime == "Positive":
            score = min(100.0, score + 15.0)
        elif momentum_regime == "Negative":
            score = max(0.0, score - 15.0)
        return max(0.0, min(100.0, score)), warnings

    @staticmethod
    def _compute_breadth_strength(breadth: dict[str, Any] | None) -> tuple[float, list[str]]:
        warnings: list[str] = []
        if not breadth:
            warnings.append("No breadth data available for breadth strength")
            return 50.0, warnings
        breadth_score = breadth.get("breadth_score", 50.0)
        if breadth_score is None:
            breadth_score = 50.0
        ad_ratio = breadth.get("advance_decline_ratio", 1.0)
        if ad_ratio is None:
            ad_ratio = 1.0
        ad_ratio = float(ad_ratio)
        if ad_ratio > 0:
            ad_score = 50.0 + (math.log2(ad_ratio) * 50.0)
        else:
            ad_score = 50.0
        ad_score = max(0.0, min(100.0, ad_score))
        strength = 0.7 * float(breadth_score) + 0.3 * ad_score
        return max(0.0, min(100.0, strength)), warnings

    @staticmethod
    def _compute_volatility_strength(regime: dict[str, Any] | None, vix: float | None) -> tuple[float, list[str]]:
        warnings: list[str] = []
        vol = None
        if regime:
            vol = regime.get("volatility")
        if vol is None and vix is not None:
            vol = vix
        if vol is None:
            warnings.append("No volatility data available")
            return 50.0, warnings
        vol = float(vol)
        if vol <= 0:
            return 50.0, warnings
        strength = 100.0 - (vol * 2.0)
        strength = max(0.0, min(100.0, strength))
        if regime:
            vol_regime = regime.get("volatility_regime", "Normal")
            if vol_regime == "Low":
                strength = min(100.0, strength + 15.0)
            elif vol_regime == "High":
                strength = max(0.0, strength - 15.0)
            elif vol_regime == "Extreme":
                strength = max(0.0, strength - 30.0)
        return max(0.0, min(100.0, strength)), warnings

    @staticmethod
    def _compute_sentiment_score(regime: dict[str, Any] | None) -> tuple[float, list[str]]:
        warnings: list[str] = []
        if not regime:
            warnings.append("No regime data available for sentiment score")
            return 50.0, warnings
        confidence = regime.get("confidence", 50.0)
        if confidence is None:
            confidence = 50.0
        score = float(confidence)
        sub_regime = regime.get("sub_regime", "Neutral")
        if sub_regime == "Bullish":
            score = min(100.0, score + 20.0)
        elif sub_regime == "Bearish":
            score = max(0.0, score - 20.0)
        regime_name = regime.get("regime", "Unknown")
        bullish_regimes = {"Accumulation", "Breakout", "Expansion"}
        bearish_regimes = {"Distribution", "Volatile"}
        if regime_name in bullish_regimes:
            score = min(100.0, score + 10.0)
        elif regime_name in bearish_regimes:
            score = max(0.0, score - 10.0)
        return max(0.0, min(100.0, score)), warnings

    # ---- Classification ----

    @staticmethod
    def _classify_strength(composite: float) -> str:
        if composite >= 75.0:
            return "Strong"
        elif composite >= 60.0:
            return "Moderate"
        elif composite >= 40.0:
            return "Neutral"
        elif composite >= 25.0:
            return "Weak"
        else:
            return "Very Weak"

    @staticmethod
    def _classify_sentiment(score: float, trend_strength: float) -> str:
        if score >= 65.0 and trend_strength >= 60.0:
            return "Bullish"
        elif score >= 55.0:
            return "Mildly Bullish"
        elif score <= 35.0 and trend_strength <= 40.0:
            return "Bearish"
        elif score <= 45.0:
            return "Mildly Bearish"
        else:
            return "Neutral"

    # ---- Helpers ----

    @staticmethod
    def _elapsed(start: float) -> float:
        return (time.perf_counter() - start) * 1000.0


# Global singleton
composite_strength_engine = CompositeStrengthEngine()
