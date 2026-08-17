"""Specialist probability models for different pattern types.

Each specialist now accepts an optional ``baseline`` dict from
:class:`ScoringEngine.score` so that the final probability is an ensemble
blend of the general-purpose models (weighted_score / confidence_weighted)
and the pattern-specific specialist model.
"""

from __future__ import annotations

from typing import Any


def _normalize_patterns(patterns: Any) -> tuple[list[dict[str, Any]], list[str]]:
    """Normalize a heterogeneous ``patterns`` list into (dict_patterns, names).

    The pipeline may supply ``patterns`` as either:
      - a list of dicts: ``[{"pattern": "Strong Momentum", "confidence": 0.9}]``
      - a list of plain strings: ``["Strong Momentum", "Breakout Imminent"]``

    This helper normalizes both to a canonical list of dicts plus a flat list
    of pattern names so all downstream consumers operate on a single contract.
    It never fabricates data: missing confidence defaults to None and is
    treated as 0.0 upstream.
    """
    dict_patterns: list[dict[str, Any]] = []
    names: list[str] = []
    for item in patterns or []:
        if isinstance(item, dict):
            name = str(item.get("pattern", ""))
            dict_patterns.append(item)
        elif isinstance(item, str):
            name = item
            dict_patterns.append({"pattern": item, "confidence": None})
        else:
            name = str(item)
            dict_patterns.append({"pattern": name, "confidence": None})
        if name:
            names.append(name)
    return dict_patterns, names


def _calculate_specialist_weight(
    candidate: dict[str, Any],
    baseline: dict[str, Any] | None,
) -> float:
    """
    Dynamically determine how much trust to place in the specialist model.

    Higher confidence in the scanner, features and patterns means
    the specialist contributes more.

    Returns a weight in [0.40, 0.85].
    """
    metadata = candidate.get("metadata") or {}

    scanner_score = float(candidate.get("score", 50.0) or 50.0)

    feature_strength = float(
        metadata.get("feature_strength", 0.50) or 0.50
    )

    baseline_confidence = 50.0

    if baseline:
        baseline_confidence = float(
            baseline.get("confidence", 50.0) or 50.0
        )

    patterns, _ = _normalize_patterns(metadata.get("patterns", []))

    if patterns:
        avg_pattern_confidence = (
            sum(
                float(p.get("confidence", 0.0) or 0.0)
                for p in patterns
            )
            / len(patterns)
        )
    else:
        avg_pattern_confidence = 0.50

    weight = (
        (scanner_score / 100.0) * 0.30 +
        feature_strength * 0.25 +
        avg_pattern_confidence * 0.25 +
        (baseline_confidence / 100.0) * 0.20
    )

    return min(
        0.85,
        max(
            0.40,
            weight,
        ),
    )


def _blend_with_baseline(
    specialist_prob: float,
    candidate: dict[str, Any],
    baseline: dict[str, Any] | None,
) -> float:
    """
    Blend specialist probability with baseline using a
    dynamic specialist weight.
    """
    if baseline is None:
        return specialist_prob

    specialist_weight = _calculate_specialist_weight(
        candidate,
        baseline,
    )

    baseline_weight = 1.0 - specialist_weight

    baseline_probability = float(
        baseline.get("probability", 0.0) or 0.0
    )

    blended = (
        specialist_weight * specialist_prob +
        baseline_weight * baseline_probability
    )

    return min(
        100.0,
        max(
            0.0,
            blended,
        ),
    )


class SpecialistProbability:
    """Base class for specialist probability models."""

    def compute(self, candidate: dict[str, Any], baseline: dict[str, Any] | None = None) -> dict[str, float]:
        """Compute probability from candidate data.

        Args:
            candidate: The candidate payload from Layer 5.
            baseline: Optional result from ScoringEngine.score() for ensemble blending.

        Returns:
            dict with keys: probability, model, pattern_type
        """
        raise NotImplementedError


class MomentumProbability(SpecialistProbability):
    """Specialist model for momentum breakout patterns."""

    def compute(self, candidate: dict[str, Any], baseline: dict[str, Any] | None = None) -> dict[str, float]:
        """Compute probability for momentum patterns.

        Higher directional confidence for Strong/Moderate Momentum.
        Pattern boost: +10-20% for matched patterns.
        Multi-pattern bonus: +5% for "Strong Momentum" + "Breakout Imminent".
        When baseline is provided, the final probability is a 60/40 blend
        of the specialist score and the ScoringEngine ensemble baseline.
        """
        score = float(candidate.get("score", 0.0) or 0.0)
        metadata = candidate.get("metadata") or {}
        feature_strength = float(metadata.get("feature_strength", 0.0) or 0.0)

        # Extract patterns (normalized to canonical dict form)
        patterns, _ = _normalize_patterns(metadata.get("patterns", []))
        pattern_boost = self._calculate_pattern_boost(patterns)

        # Base formula for momentum: 60% score + 20% feature_strength + pattern_boost
        base_prob = (score * 0.60) + (feature_strength * 20.0)

        # Apply pattern boost
        prob_with_pattern = base_prob + pattern_boost

        # Multi-pattern bonus for cross-category confirmation
        multi_pattern_bonus = self._calculate_multi_pattern_bonus(patterns)

        probability = min(100.0, max(0.0, prob_with_pattern * (1.0 + multi_pattern_bonus)))

        # Blend with ScoringEngine baseline so the injected engine is not dead code
        probability = _blend_with_baseline(
            probability,
            candidate,
            baseline,
        )

        return {
            "probability": round(probability, 2),
            "model": "momentum_specialist",
            "pattern_type": "momentum",
            "pattern_boost": pattern_boost,
            "multi_pattern_bonus": multi_pattern_bonus,
            "specialist_weight": round(
                _calculate_specialist_weight(
                    candidate,
                    baseline,
                ),
                3,
            ),
        }

    def _calculate_pattern_boost(self, patterns: list) -> float:
        """Calculate boost for momentum-aligned patterns."""
        pattern_names = [p.get("pattern", "") for p in patterns]
        boost = 0.0

        # Momentum patterns: Strong Momentum, Moderate Momentum
        momentum_patterns = [p for p in patterns if "Momentum" in p.get("pattern", "")]
        for p in momentum_patterns:
            confidence = p.get("confidence", 0.0) or 0.0
            if "Strong" in p.get("pattern", ""):
                boost += 20.0 * confidence  # Strong momentum: +20 * confidence
            else:
                boost += 12.0 * confidence  # Moderate momentum: +12 * confidence

        return min(20.0, boost)  # Cap at +20

    def _calculate_multi_pattern_bonus(self, patterns: list) -> float:
        """Calculate bonus for multi-pattern confirmation."""
        if len(patterns) < 2:
            return 0.0

        # Check for cross-category patterns
        has_momentum = any("Momentum" in p.get("pattern", "") for p in patterns)
        has_breakout = any("Breakout" in p.get("pattern", "") for p in patterns)
        has_flow = any("Flow" in p.get("pattern", "") or "Positioning" in p.get("pattern", "") for p in patterns)

        categories = sum([has_momentum, has_breakout, has_flow])

        if categories >= 2:
            # Multi-pattern bonus: +5% if different categories
            min_confidence = min([p.get("confidence", 0.0) or 0.0 for p in patterns])
            return 0.05 * min_confidence  # +5% * min confidence

        return 0.0


class ReversionProbability(SpecialistProbability):
    """Specialist model for mean reversion patterns."""

    def compute(self, candidate: dict[str, Any], baseline: dict[str, Any] | None = None) -> dict[str, float]:
        """Compute probability for reversion patterns.

        Higher reversion probability for Magnet/Reversal patterns.
        Pattern boost: +15-25% for matched patterns.
        Multi-pattern bonus: +5% for "Magnet Near Spot" + "Reversal Zone".
        When baseline is provided, the final probability is a 60/40 blend
        of the specialist score and the ScoringEngine ensemble baseline.
        """
        score = float(candidate.get("score", 0.0) or 0.0)
        metadata = candidate.get("metadata") or {}
        feature_strength = float(metadata.get("feature_strength", 0.0) or 0.0)

        # Extract patterns (normalized to canonical dict form)
        patterns, _ = _normalize_patterns(metadata.get("patterns", []))
        pattern_boost = self._calculate_pattern_boost(patterns)

        # Base formula for reversion: 55% score + 25% feature_strength + pattern_boost
        base_prob = (score * 0.55) + (feature_strength * 25.0)

        # Apply pattern boost
        prob_with_pattern = base_prob + pattern_boost

        # Multi-pattern bonus
        multi_pattern_bonus = self._calculate_multi_pattern_bonus(patterns)

        probability = min(100.0, max(0.0, prob_with_pattern * (1.0 + multi_pattern_bonus)))

        # Blend with ScoringEngine baseline so the injected engine is not dead code
        probability = _blend_with_baseline(
            probability,
            candidate,
            baseline,
        )

        return {
            "probability": round(probability, 2),
            "model": "reversion_specialist",
            "pattern_type": "reversion",
            "pattern_boost": pattern_boost,
            "multi_pattern_bonus": multi_pattern_bonus,
            "specialist_weight": round(
                _calculate_specialist_weight(
                    candidate,
                    baseline,
                ),
                3,
            ),
        }

    def _calculate_pattern_boost(self, patterns: list) -> float:
        """Calculate boost for reversion-aligned patterns."""
        boost = 0.0

        # Reversion patterns: Magnet Near Spot, Reversal Zone, PCR Extreme
        reversion_keywords = ["Magnet", "Reversal", "PCR"]
        reversion_patterns = [p for p in patterns if any(kw in p.get("pattern", "") for kw in reversion_keywords)]

        for p in reversion_patterns:
            confidence = p.get("confidence", 0.0) or 0.0
            if "Magnet" in p.get("pattern", ""):
                boost += 25.0 * confidence  # Magnet: +25 * confidence
            else:
                boost += 18.0 * confidence  # Others: +18 * confidence

        return min(25.0, boost)  # Cap at +25

    def _calculate_multi_pattern_bonus(self, patterns: list) -> float:
        """Calculate bonus for multi-pattern confirmation."""
        if len(patterns) < 2:
            return 0.0

        # Check for cross-category patterns
        reversion_keywords = ["Magnet", "Reversal", "PCR"]
        has_reversion = any(any(kw in p.get("pattern", "") for kw in reversion_keywords) for p in patterns)
        has_flow = any("Flow" in p.get("pattern", "") or "Positioning" in p.get("pattern", "") for p in patterns)
        has_momentum = any("Momentum" in p.get("pattern", "") for p in patterns)

        categories = sum([has_reversion, has_flow, has_momentum])

        if categories >= 2:
            min_confidence = min([p.get("confidence", 0.0) or 0.0 for p in patterns])
            return 0.05 * min_confidence  # +5% * min confidence

        return 0.0


class VolatilityProbability(SpecialistProbability):
    """Specialist model for volatility regime patterns."""

    def compute(self, candidate: dict[str, Any], baseline: dict[str, Any] | None = None) -> dict[str, float]:
        """Compute probability for volatility patterns.

        Regime-aware probability for squeeze/expansion patterns.
        Pattern boost: +10-15% for matched patterns.
        Regime sensitivity: ±10% based on current IV environment.
        When baseline is provided, the final probability is a 60/40 blend
        of the specialist score and the ScoringEngine ensemble baseline.
        """
        score = float(candidate.get("score", 0.0) or 0.0)
        metadata = candidate.get("metadata") or {}
        feature_strength = float(metadata.get("feature_strength", 0.0) or 0.0)

        # Extract patterns and regime (patterns normalized to dict form)
        patterns, _ = _normalize_patterns(metadata.get("patterns", []))
        pattern_boost = self._calculate_pattern_boost(patterns)

        # Detect implied regime from patterns
        implied_regime = self._detect_regime(patterns)

        # Base formula for volatility: 50% score + 30% feature_strength + pattern_boost
        base_prob = (score * 0.50) + (feature_strength * 30.0)

        # Apply pattern boost
        prob_with_pattern = base_prob + pattern_boost

        # Apply regime adjustment
        regime_adjustment = self._calculate_regime_adjustment(implied_regime, patterns)

        probability = min(100.0, max(0.0, prob_with_pattern * (1.0 + regime_adjustment)))

        # Blend with ScoringEngine baseline so the injected engine is not dead code
        probability = _blend_with_baseline(
            probability,
            candidate,
            baseline,
        )

        return {
            "probability": round(probability, 2),
            "model": "volatility_specialist",
            "pattern_type": "volatility",
            "pattern_boost": pattern_boost,
            "regime_adjustment": regime_adjustment,
            "implied_regime": implied_regime,
            "specialist_weight": round(
                _calculate_specialist_weight(
                    candidate,
                    baseline,
                ),
                3,
            ),
        }

    def _calculate_pattern_boost(self, patterns: list) -> float:
        """Calculate boost for volatility-aligned patterns."""
        boost = 0.0

        # Volatility patterns: Volatility Expansion, Volatility Squeeze, Gamma Exposure
        volatility_keywords = ["Volatility", "Gamma", "Squeeze", "Expansion"]
        volatility_patterns = [p for p in patterns if any(kw in p.get("pattern", "") for kw in volatility_keywords)]

        for p in volatility_patterns:
            confidence = p.get("confidence", 0.0) or 0.0
            if "Expansion" in p.get("pattern", ""):
                boost += 15.0 * confidence  # Expansion: +15 * confidence
            else:
                boost += 10.0 * confidence  # Others: +10 * confidence

        return min(15.0, boost)  # Cap at +15

    def _detect_regime(self, patterns: list) -> str:
        """Detect implied market regime from patterns."""
        pattern_names = [p.get("pattern", "") for p in patterns]

        if any("Expansion" in p for p in pattern_names):
            return "VOLATILITY_SPIKE"
        elif any("Squeeze" in p for p in pattern_names):
            return "CONSOLIDATION"
        else:
            return "NEUTRAL"

    def _calculate_regime_adjustment(self, regime: str, patterns: list) -> float:
        """Calculate regime-based probability adjustment."""
        if regime == "VOLATILITY_SPIKE":
            return 0.10  # +10% for expansion
        elif regime == "CONSOLIDATION":
            # Consolidation with squeeze → tight range, lower prob for wide moves
            return -0.05  # -5% for squeeze in consolidation
        else:
            return 0.0  # Neutral


class BaselineProbability(SpecialistProbability):
    """Fallback baseline model when no patterns detected."""

    def compute(self, candidate: dict[str, Any], baseline: dict[str, Any] | None = None) -> dict[str, float]:
        """Fallback baseline probability calculation.

        When a ScoringEngine baseline is available it is returned directly
        (since there are no specialist patterns to contribute).
        """
        # If we have a ScoringEngine baseline, use it directly
        if baseline is not None:
            prob = float(baseline.get("probability", 50.0) or 50.0)
            conf = float(baseline.get("confidence", 50.0) or 50.0)
            return {
                "probability": round(prob, 2),
                "model": "baseline_ensemble",
                "pattern_type": "none",
                "scoring_confidence": conf,
            }

        # Fully fallback when no scoring engine available
        score = float(candidate.get("score", 0.0) or 0.0)
        metadata = candidate.get("metadata") or {}
        feature_strength = float(metadata.get("feature_strength", 0.0) or 0.0)
        sentiment_score = float(metadata.get("sentiment_score", 0.0) or 0.0)

        # Generic formula: 60% score + 20% feature + 10% sentiment
        probability = min(100.0, max(0.0, (score * 0.60) + (feature_strength * 20.0) + (sentiment_score * 10.0)))

        return {
            "probability": round(probability, 2),
            "model": "baseline",
            "pattern_type": "none",
        }


def get_specialist_model(pattern_type: str) -> SpecialistProbability:
    """Get specialist model based on pattern type."""
    models = {
        "momentum": MomentumProbability(),
        "reversion": ReversionProbability(),
        "volatility": VolatilityProbability(),
    }
    return models.get(pattern_type, BaselineProbability())


def detect_pattern_type(patterns: Any) -> str:
    """Detect dominant pattern type from pattern list."""
    if not patterns:
        return "none"

    _, pattern_names = _normalize_patterns(patterns)

    # Momentum patterns
    if any("Momentum" in name or "Breakout" in name for name in pattern_names):
        return "momentum"

    # Reversion patterns
    if any("Magnet" in name or "Reversal" in name or "PCR" in name for name in pattern_names):
        return "reversion"

    # Volatility patterns
    if any("Volatility" in name or "Gamma" in name or "Squeeze" in name or "Expansion" in name for name in pattern_names):
        return "volatility"

    return "none"

