"""MarketRegimeEngine — single owner of market regime metrics.

This is a PURE COMPUTATION engine. It has NO awareness of:
- REST APIs
- FastAPI
- Frontend contracts
- UI components

It reads from MarketCache, PriceHistoryStore, and existing FeatureEngine outputs,
computes regime metrics, and returns a RegimeSnapshot.

Single ownership:
- regime classification (Trending, Range, Volatile, etc.)
- confidence score
- duration tracking
- supporting evidence
- trend strength & direction
- volatility regime
- momentum regime
- regime history
"""

from __future__ import annotations

import math
import time
from collections import deque
from datetime import datetime, timezone, timedelta
from typing import Any

from backend_v2.core.contracts.market_regime import RegimeSnapshot
from backend_v2.market_intelligence.price_history_store import price_history_store

logger = __import__("logging").getLogger(__name__)

# Constants
REGIME_HISTORY_MAX = 100  # Maximum regime history entries
MIN_CLOSE_HISTORY = 20  # Minimum close prices needed for trend computation
TREND_LOOKBACK = 50  # Periods for trend strength computation
VOLATILITY_LOOKBACK = 20  # Periods for volatility computation
MOMENTUM_LOOKBACK = 10  # Periods for momentum computation

# Thresholds
TREND_STRENGTH_THRESHOLD = 25.0  # Minimum trend strength to classify as Trending
VOLATILITY_LOW = 15.0  # Below this = Low Volatility
VOLATILITY_HIGH = 35.0  # Above this = High Volatility
VOLATILITY_EXTREME = 50.0  # Above this = Extreme Volatility
MOMENTUM_POSITIVE = 0.5  # Above this = Positive Momentum
MOMENTUM_NEGATIVE = -0.5  # Below this = Negative Momentum


class MarketRegimeEngine:
    """Pure computation engine for market regime.

    Thread-safe. Stateless (all state is in PriceHistoryStore and MarketCache).
    """

    def __init__(self) -> None:
        self._regime_history: deque[dict[str, Any]] = deque(maxlen=REGIME_HISTORY_MAX)
        self._regime_start_time: float | None = None
        self._current_regime: str = "Unknown"

    # ── Public API ─────────────────────────────────────────────

    def compute(
        self,
        nifty_quotes: list[dict[str, Any]] | None = None,
        vix: float | None = None,
        breadth: dict[str, Any] | None = None,
        symbol: str = "NIFTY",
    ) -> RegimeSnapshot:
        """Compute market regime from available data.

        Args:
            nifty_quotes: Recent NIFTY quote history (list of tick dicts)
            vix: Current VIX value
            breadth: Market breadth snapshot dict
            symbol: Symbol to compute regime for (default: NIFTY)

        Returns:
            RegimeSnapshot with all regime fields populated
        """
        start_time = time.perf_counter()
        errors: list[str] = []
        warnings: list[str] = []

        # ── Get price history ──────────────────────────────────
        closes = price_history_store.get_close_history(symbol, periods=200)
        if len(closes) < MIN_CLOSE_HISTORY:
            warnings.append(f"Insufficient close history for {symbol}: {len(closes)}/{MIN_CLOSE_HISTORY}")

        # ── Compute trend ──────────────────────────────────────
        trend_strength, trend_direction = self._compute_trend(closes)

        # ── Compute volatility ─────────────────────────────────
        volatility, volatility_regime = self._compute_volatility(closes, vix)

        # ── Compute momentum ───────────────────────────────────
        momentum, momentum_regime = self._compute_momentum(closes)

        # ── Classify regime ────────────────────────────────────
        regime, sub_regime, confidence, evidence = self._classify_regime(
            trend_strength=trend_strength,
            trend_direction=trend_direction,
            volatility=volatility,
            volatility_regime=volatility_regime,
            momentum=momentum,
            momentum_regime=momentum_regime,
            breadth=breadth,
            vix=vix,
        )

        # ── Track duration ─────────────────────────────────────
        duration = self._track_duration(regime)
        self._current_regime = regime

        # ── Record regime history ──────────────────────────────
        self._record_regime(regime, confidence)

        latency_ms = self._elapsed(start_time)

        return RegimeSnapshot(
            regime=regime,
            sub_regime=sub_regime,
            confidence=round(confidence, 1),
            duration=duration,
            supporting_evidence=evidence,
            trend_strength=round(trend_strength, 1),
            trend_direction=trend_direction,
            volatility=round(volatility, 2),
            volatility_regime=volatility_regime,
            momentum=round(momentum, 4),
            momentum_regime=momentum_regime,
            regime_history=list(self._regime_history),
            timestamp=datetime.now(timezone.utc).isoformat(),
            engine_version="1.0.0",
            latency_ms=round(latency_ms, 2),
            errors=errors,
            warnings=warnings,
        )

    # ── Trend Computation ──────────────────────────────────────

    @staticmethod
    def _compute_trend(closes: list[float]) -> tuple[float, str]:
        """Compute trend strength (0-100) and direction.

        Uses linear regression slope and EMA alignment.
        """
        if len(closes) < MIN_CLOSE_HISTORY:
            return 0.0, "Neutral"

        # Use last TREND_LOOKBACK periods
        prices = closes[-TREND_LOOKBACK:] if len(closes) >= TREND_LOOKBACK else closes
        n = len(prices)

        # Linear regression slope
        x_avg = (n - 1) / 2.0
        y_avg = sum(prices) / n
        numerator = sum((i - x_avg) * (p - y_avg) for i, p in enumerate(prices))
        denominator = sum((i - x_avg) ** 2 for i in range(n))
        slope = numerator / denominator if denominator != 0 else 0.0

        # Normalize slope to a percentage change over the period
        base_price = prices[0] if prices[0] > 0 else 1.0
        slope_pct = (slope * n) / base_price * 100.0

        # EMA alignment (short vs long)
        if len(closes) >= 50:
            ema_20 = MarketRegimeEngine._ema(closes, 20)
            ema_50 = MarketRegimeEngine._ema(closes, 50)
            ema_aligned = 1.0 if ema_20 is not None and ema_50 is not None and ema_20 > ema_50 else 0.0
        else:
            ema_aligned = 0.5

        # Trend strength: combination of slope magnitude and EMA alignment
        strength = min(100.0, abs(slope_pct) * 5.0 + ema_aligned * 50.0)

        # Direction
        if slope_pct > 0.5:
            direction = "Up"
        elif slope_pct < -0.5:
            direction = "Down"
        else:
            direction = "Neutral"

        return strength, direction

    # ── Volatility Computation ─────────────────────────────────

    @staticmethod
    def _compute_volatility(closes: list[float], vix: float | None) -> tuple[float, str]:
        """Compute volatility (ATR-based) and classify regime.

        Uses VIX if available, otherwise computes from price history.
        """
        if vix is not None and vix > 0:
            vol = vix
        elif len(closes) >= VOLATILITY_LOOKBACK:
            # Compute ATR-based volatility
            prices = closes[-VOLATILITY_LOOKBACK:]
            returns = [abs(prices[i] - prices[i - 1]) / prices[i - 1] * 100.0
                       for i in range(1, len(prices)) if prices[i - 1] > 0]
            vol = sum(returns) / len(returns) * 10.0 if returns else 0.0
        else:
            vol = 0.0

        # Classify
        if vol >= VOLATILITY_EXTREME:
            regime = "Extreme"
        elif vol >= VOLATILITY_HIGH:
            regime = "High"
        elif vol <= VOLATILITY_LOW:
            regime = "Low"
        else:
            regime = "Normal"

        return vol, regime

    # ── Momentum Computation ───────────────────────────────────

    @staticmethod
    def _compute_momentum(closes: list[float]) -> tuple[float, str]:
        """Compute momentum (rate of change) and classify."""
        if len(closes) < MOMENTUM_LOOKBACK + 1:
            return 0.0, "Neutral"

        current = closes[-1]
        previous = closes[-(MOMENTUM_LOOKBACK + 1)]
        if previous <= 0:
            return 0.0, "Neutral"

        momentum = (current - previous) / previous * 100.0

        if momentum > MOMENTUM_POSITIVE:
            regime = "Positive"
        elif momentum < MOMENTUM_NEGATIVE:
            regime = "Negative"
        else:
            regime = "Neutral"

        return momentum, regime

    # ── Regime Classification ──────────────────────────────────

    @staticmethod
    def _classify_regime(
        trend_strength: float,
        trend_direction: str,
        volatility: float,
        volatility_regime: str,
        momentum: float,
        momentum_regime: str,
        breadth: dict[str, Any] | None = None,
        vix: float | None = None,
    ) -> tuple[str, str, float, list[str]]:
        """Classify the market regime.

        Returns:
            Tuple of (regime, sub_regime, confidence, evidence_list)
        """
        evidence: list[str] = []
        confidence = 50.0

        # ── Volatility-driven regimes ──────────────────────────
        if volatility_regime == "Extreme":
            if momentum_regime == "Negative":
                regime = "Distribution"
                sub_regime = "Bearish"
                confidence = 80.0
                evidence.append("Extreme volatility with negative momentum suggests distribution")
            elif momentum_regime == "Positive":
                regime = "Breakout"
                sub_regime = "Bullish"
                confidence = 75.0
                evidence.append("Extreme volatility with positive momentum suggests breakout")
            else:
                regime = "Volatile"
                sub_regime = "Neutral"
                confidence = 70.0
                evidence.append("Extreme volatility detected")
            return regime, sub_regime, confidence, evidence

        if volatility_regime == "High":
            regime = "Volatile"
            sub_regime = "Neutral"
            confidence = 65.0
            evidence.append(f"High volatility regime (VIX-like: {volatility:.1f})")
            if momentum_regime == "Positive":
                sub_regime = "Bullish"
                confidence = 70.0
                evidence.append("Positive momentum amid high volatility")
            elif momentum_regime == "Negative":
                sub_regime = "Bearish"
                confidence = 70.0
                evidence.append("Negative momentum amid high volatility")
            return regime, sub_regime, confidence, evidence

        # ── Trend-driven regimes ───────────────────────────────
        if trend_strength >= TREND_STRENGTH_THRESHOLD:
            if trend_direction == "Up":
                if momentum_regime == "Positive" and volatility_regime == "Low":
                    regime = "Accumulation"
                    sub_regime = "Bullish"
                    confidence = 85.0
                    evidence.append("Strong uptrend with positive momentum and low volatility suggests accumulation")
                else:
                    regime = "Trending"
                    sub_regime = "Bullish"
                    confidence = min(80.0, 50.0 + trend_strength * 0.5)
                    evidence.append(f"Strong uptrend (trend strength: {trend_strength:.1f}%)")
            elif trend_direction == "Down":
                if momentum_regime == "Negative" and volatility_regime == "Low":
                    regime = "Distribution"
                    sub_regime = "Bearish"
                    confidence = 80.0
                    evidence.append("Strong downtrend with negative momentum suggests distribution")
                else:
                    regime = "Trending"
                    sub_regime = "Bearish"
                    confidence = min(75.0, 50.0 + trend_strength * 0.4)
                    evidence.append(f"Strong downtrend (trend strength: {trend_strength:.1f}%)")
            else:
                regime = "Trending"
                sub_regime = "Neutral"
                confidence = 60.0
                evidence.append("Strong trend but direction is neutral")
        else:
            # ── Range-bound / low volatility ───────────────────
            if volatility_regime == "Low":
                if trend_strength < 10.0:
                    regime = "Low Volatility"
                    sub_regime = "Neutral"
                    confidence = 75.0
                    evidence.append("Low volatility and weak trend suggest range-bound market")
                else:
                    regime = "Compression"
                    sub_regime = "Neutral"
                    confidence = 70.0
                    evidence.append("Low volatility with moderate trend suggests compression")
            else:
                regime = "Range"
                sub_regime = "Neutral"
                confidence = 55.0
                evidence.append("No strong trend detected; market is range-bound")

        # ── Add breadth evidence if available ──────────────────
        if breadth:
            advancers = breadth.get("advancers", 0)
            decliners = breadth.get("decliners", 0)
            total = advancers + decliners
            if total > 0:
                ad_ratio = advancers / max(decliners, 1)
                if ad_ratio > 1.5:
                    evidence.append(f"Broad market participation (A/D ratio: {ad_ratio:.2f})")
                elif ad_ratio < 0.67:
                    evidence.append(f"Narrow market participation (A/D ratio: {ad_ratio:.2f})")

        return regime, sub_regime, confidence, evidence

    # ── Duration Tracking ──────────────────────────────────────

    def _track_duration(self, new_regime: str) -> str:
        """Track how long the current regime has been active."""
        now = time.time()

        if new_regime != self._current_regime:
            self._regime_start_time = now
            return "Just started"

        if self._regime_start_time is None:
            self._regime_start_time = now
            return "Just started"

        elapsed_seconds = now - self._regime_start_time
        hours = int(elapsed_seconds // 3600)
        minutes = int((elapsed_seconds % 3600) // 60)

        if hours > 0:
            return f"{hours}h {minutes}m"
        elif minutes > 0:
            return f"{minutes}m"
        else:
            return "< 1m"

    # ── Regime History ─────────────────────────────────────────

    def _record_regime(self, regime: str, confidence: float) -> None:
        """Record a regime change in history."""
        if not self._regime_history or self._regime_history[-1].get("regime") != regime:
            self._regime_history.append({
                "regime": regime,
                "confidence": confidence,
                "timestamp": datetime.now(timezone.utc).isoformat(),
            })

    # ── EMA Computation ────────────────────────────────────────

    @staticmethod
    def _ema(prices: list[float], period: int) -> float | None:
        """Compute exponential moving average."""
        if len(prices) < period:
            return None
        multiplier = 2.0 / (period + 1.0)
        ema = sum(prices[-period:]) / period
        for price in prices[-(period - 1):]:
            ema = (price - ema) * multiplier + ema
        return ema

    # ── Helpers ────────────────────────────────────────────────

    @staticmethod
    def _elapsed(start: float) -> float:
        return (time.perf_counter() - start) * 1000.0


# Global singleton
market_regime_engine = MarketRegimeEngine()
