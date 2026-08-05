"""Enhanced Layer 5 scanner engine with pattern-aware confidence and risk filtering.

Layer 5 performs evidence fusion ONLY. Patterns, risks, contribution breakdown
and the ``pattern_score`` / ``risk_score`` sub-scores are consumed from the
Layer 4 feature vector. This enhancer NEVER re-derives indicators or invokes
Layer 4 private helpers.
"""

from typing import Any


class ScannerEnhancer:
    """Enhance scanner outputs with pattern-aware confidence and risk filtering.

    This module bridges Layer 4 (Feature Engineering) insights into Layer 5 (Scanners)
    to provide:
    - Pattern-aware confidence adjustment
    - Risk pre-filtering
    - Contribution-based weighting
    - Multi-pattern confirmation boosts
    """

    def __init__(self, evolved_weights: dict[str, float] | None = None):
        """Initialize with optional evolved weights for contribution analysis."""
        self.evolved_weights = evolved_weights or {
            "pcr": 0.21, "flow": 0.17, "gamma": 0.25,
            "momentum": 0.14, "max_pain": 0.23
        }

    def enhance_candidate(
        self,
        candidate: dict[str, Any],
        feature_vector: dict[str, Any],
        market_data: dict[str, Any] | None = None
    ) -> dict[str, Any]:
        """Enhance a scanner candidate with pattern and risk insights.

        Layer 5 performs evidence fusion ONLY. Patterns, risks, contribution
        breakdown and the ``pattern_score`` / ``risk_score`` sub-scores are
        consumed from the Layer 4 feature vector. This enhancer NEVER
        re-derives indicators or invokes Layer 4 private helpers.

        Args:
            candidate: Original scanner candidate with score, reason, metadata
            feature_vector: Complete feature vector from Layer 4
            market_data: Optional market context

        Returns:
            Enhanced candidate with adjusted confidence, patterns, and risks
        """
        # Authoritative Layer 4 artifacts (evidence fusion only).
        breakdown = feature_vector.get("contribution_breakdown") or {}
        patterns = breakdown.get("matched_patterns") or []
        risks = breakdown.get("identified_risks") or []
        pattern_score = float(feature_vector.get("pattern_score", 0.0) or 0.0)
        risk_score = float(feature_vector.get("risk_score", 1.0) or 1.0)

        # Apply enhancements
        enhanced = {
            **candidate,
            "original_score": candidate.get("score", 0.0),
            "patterns": patterns,
            "risks": risks,
            "contribution_breakdown": breakdown,
            "pattern_score": pattern_score,
            "risk_score": risk_score,
        }

        # Step 1: Apply pattern matching boost (scaled by confidence)
        pattern_boost = self._calculate_pattern_boost(
            candidate.get("metadata", {}).get("scanner_name", ""),
            patterns
        )
        enhanced["pattern_boost"] = pattern_boost

        # Step 2: Calculate risk reduction
        risk_reduction = self._calculate_risk_reduction(risks)
        enhanced["risk_reduction"] = risk_reduction

        # Step 3: Calculate contribution weight
        contribution_weight = self._calculate_contribution_weight(
            breakdown, candidate.get("metadata", {}).get("scanner_name", "")
        )
        enhanced["contribution_weight"] = contribution_weight

        # Step 4: Calculate final adjusted score
        original_score = float(candidate.get("score", 0.0) or 0.0)
        adjusted_score = self._calculate_adjusted_score(
            original_score, pattern_boost, risk_reduction, contribution_weight
        )
        enhanced["score"] = min(100.0, max(0.0, adjusted_score))

        # Step 5: HARD-only rejection flag (Layer 5 must never apply trading constraint filters).
        # Keep a field for compatibility, but default to False.
        # Any soft trading constraints are converted into informational execution_metrics.
        enhanced["hard_reject"] = False

        # Execution metrics annotations (informational only; do NOT gate pipeline).
        execution_metrics = {
            "spread": float(feature_vector.get("spread_pct", 0.0) or 0.0),
            "volume": float(market_data.get("volume", 0.0) if isinstance(market_data, dict) else 0.0),
            "oi": float(market_data.get("oi", 0.0) if isinstance(market_data, dict) else 0.0),
            "iv": float(market_data.get("iv", 0.0) if isinstance(market_data, dict) else 0.0),
            "pcr": float(market_data.get("pcr", 1.0) if isinstance(market_data, dict) else 1.0),
            "gamma": float(market_data.get("gamma", 0.0) if isinstance(market_data, dict) else 0.0),
            "liquidity_score": float(feature_vector.get("liquidity_score", 0.0) or 0.0),
            "execution_risk": "HIGH" if any(r.get("severity") == "HIGH" for r in risks) else ("MEDIUM" if any(r.get("severity") == "MEDIUM" for r in risks) else "LOW"),
            "tradable_reason": ", ".join([r.get("reason") for r in risks[:2]]) if risks else "No execution risks detected",
        }
        enhanced["execution_metrics"] = execution_metrics

        # Step 6: Add detailed explanation
        enhanced["enhancement_explanation"] = self._build_enhancement_explanation(
            original_score, enhanced["score"], pattern_boost,
            risk_reduction, contribution_weight, patterns, risks
        )

        return enhanced

    @staticmethod
    def _calculate_pattern_boost(scanner_name: str, patterns: list[dict[str, Any]]) -> float:
        """Calculate confidence boost based on pattern matching, scaled by confidence.

        The boost is proportional to the average confidence of matched patterns.
        Max boost is 25 points.

        Pattern alignment:
        - momentum_burst → Strong Momentum, Moderate Momentum
        - gamma_squeeze → Volatility Squeeze, Volatility Expansion
        - mean_reversion → Magnet Near Spot, Max Pain Clustering
        - smart_positioning → Flow Imbalance
        - expiry_anomaly → Volatility Expansion
        """
        if not patterns:
            return 0.0

        pattern_alignment = {
            "momentum_burst": ["Strong Momentum", "Moderate Momentum"],
            "gamma_squeeze": ["Volatility Squeeze", "Volatility Expansion"],
            "mean_reversion": ["Magnet Near Spot", "Max Pain Clustering"],
            "smart_positioning": ["Bullish Flow Imbalance", "Bearish Flow Imbalance"],
            "expiry_anomaly": ["Volatility Expansion"],
        }

        aligned_patterns = pattern_alignment.get(scanner_name, [])
        if not aligned_patterns:
            return 0.0

        # Find matching patterns
        matches = [p for p in patterns if p.get("pattern") in aligned_patterns]
        if not matches:
            return 0.0

        # Compute average confidence of matched patterns
        total_confidence = sum(p.get("confidence", 0.0) for p in matches)
        avg_confidence = total_confidence / len(matches)

        # Max boost is 25 points, scaled by confidence
        max_boost = 25.0
        boost = max_boost * avg_confidence

        return round(min(25.0, boost), 2)

    @staticmethod
    def _calculate_risk_reduction(risks: list[dict[str, str]]) -> float:
        """Calculate confidence reduction based on identified risks.

        Severity mappings:
        - HIGH: -15 points per risk
        - MEDIUM: -8 points per risk
        """
        if not risks:
            return 0.0

        reduction = 0.0
        for risk in risks:
            severity = risk.get("severity", "MEDIUM")
            if severity == "HIGH":
                reduction += 15.0
            elif severity == "MEDIUM":
                reduction += 8.0

        return round(min(50.0, reduction), 2)  # Cap at -50 points

    @staticmethod
    def _calculate_contribution_weight(breakdown: dict[str, Any], scanner_name: str) -> float:
        """Calculate weighting factor based on contribution breakdown.

        Scanner types use different components:
        - momentum_burst: momentum_component (weight 0.14) + feature_strength
        - gamma_squeeze: gamma_component (weight 0.25) + sentiment
        - mean_reversion: max_pain_component (weight 0.23) + feature_strength
        - smart_positioning: flow_component (weight 0.17)
        - expiry_anomaly: sentiment + volatility components
        """
        if not breakdown or "contributions" not in breakdown:
            return 1.0  # No adjustment if no breakdown

        contributions = breakdown["contributions"]
        feature_strength = breakdown.get("feature_strength", 0.5)

        weights = {
            "momentum_burst": (
                contributions.get("momentum_component", {}).get("value", 0.5) * 0.5 +
                feature_strength * 0.5
            ),
            "gamma_squeeze": (
                contributions.get("gamma_component", {}).get("value", 0.5) * 0.5 +
                contributions.get("sentiment_component", {}).get("value", 0.5) * 0.5
            ),
            "mean_reversion": (
                contributions.get("max_pain_component", {}).get("value", 0.5) * 0.6 +
                feature_strength * 0.4
            ),
            "smart_positioning": (
                contributions.get("flow_component", {}).get("value", 0.5)
            ),
            "expiry_anomaly": (
                contributions.get("sentiment_component", {}).get("value", 0.5) * 0.5 +
                (1.0 - feature_strength) * 0.5  # Inverse: lower strength = more anomaly
            ),
        }

        base_weight = weights.get(scanner_name, 0.7)
        # Convert 0-1 weight to multiplier (0.8x to 1.2x)
        return round(0.8 + (base_weight * 0.4), 3)

    @staticmethod
    def _calculate_adjusted_score(
        original_score: float,
        pattern_boost: float,
        risk_reduction: float,
        contribution_weight: float
    ) -> float:
        """Calculate final adjusted score."""
        # Apply contribution weight first
        weighted_score = original_score * contribution_weight

        # Apply pattern boost and risk reduction
        adjusted = weighted_score + pattern_boost - risk_reduction

        return round(adjusted, 2)

    @staticmethod
    def _should_filter_candidate(risks: list[dict[str, str]], score: float) -> bool:
        """DEPRECATED (Layer 5 HARD-only refactor).

        Trading constraints must not be used to discard candidates in Layer 5.
        This method is retained only for backward compatibility.
        """
        return False

    @staticmethod
    def _get_filter_reason(risks: list[dict[str, str]]) -> str:
        """Get reason for filtering candidate."""
        high_severity_risks = [r for r in risks if r.get("severity") == "HIGH"]
        if len(high_severity_risks) > 1:
            return f"Multiple high-severity risks: {len(high_severity_risks)} detected"

        liquidity_risks = [r for r in risks if r.get("type") == "LIQUIDITY_RISK"]
        critical = [r for r in liquidity_risks if r.get("severity") == "HIGH"]
        if critical:
            return "Critical liquidity risk: Wide spreads, contract not tradeable"

        return "Score dropped below threshold after risk adjustment"

    @staticmethod
    def _build_enhancement_explanation(
        original_score: float,
        adjusted_score: float,
        pattern_boost: float,
        risk_reduction: float,
        contribution_weight: float,
        patterns: list[dict[str, Any]],
        risks: list[dict[str, str]]
    ) -> dict[str, Any]:
        """Build explanation for confidence enhancement."""
        patterns_text = (
            f", ".join([f"{p['pattern']} ({p['confidence']:.0%})" for p in patterns[:3]])
            if patterns else "No patterns detected"
        )

        risks_text = (
            f", ".join([f"{r['type']} ({r['severity']})" for r in risks[:2]])
            if risks else "No risks detected"
        )

        summary = (
            f"Original score: {original_score:.1f} → Adjusted: {adjusted_score:.1f}. "
            f"Pattern boost: +{pattern_boost:.1f}, Risk reduction: -{risk_reduction:.1f}, "
            f"Contribution weight: {contribution_weight:.2f}x. "
            f"Patterns: {patterns_text}. Risks: {risks_text}."
        )

        return {
            "summary": summary,
            "score_change": adjusted_score - original_score,
            "pattern_boost": pattern_boost,
            "risk_reduction": risk_reduction,
            "contribution_weight": contribution_weight,
            "patterns_detected": patterns_text,
            "risks_detected": risks_text,
        }


class PatternMatcher:
    """Match detected patterns to scanner types for confirmation."""

    @staticmethod
    def get_pattern_matches(scanner_name: str, patterns: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """Get patterns that align with scanner type."""
        alignment = {
            "momentum_burst": ["Strong Momentum", "Moderate Momentum"],
            "gamma_squeeze": ["Volatility Squeeze"],
            "mean_reversion": ["Magnet Near Spot", "Max Pain Clustering"],
            "smart_positioning": ["Bullish Flow Imbalance", "Bearish Flow Imbalance"],
            "expiry_anomaly": ["Volatility Expansion"],
        }

        aligned = alignment.get(scanner_name, [])
        return [p for p in patterns if p.get("pattern") in aligned]

    @staticmethod
    def has_multi_pattern_confirmation(patterns: list[dict[str, Any]]) -> bool:
        """Check if multiple independent patterns are present."""
        if len(patterns) < 2:
            return False

        # Ensure patterns are from different categories
        categories = {
            "momentum": ["Strong Momentum", "Moderate Momentum"],
            "mean_reversion": ["Magnet Near Spot", "Max Pain Clustering"],
            "volatility": ["Volatility Expansion", "Volatility Squeeze"],
            "flow": ["Bullish Flow Imbalance", "Bearish Flow Imbalance"],
        }

        detected_categories = set()
        for pattern in patterns:
            pattern_name = pattern.get("pattern", "")
            for cat, patterns_in_cat in categories.items():
                if pattern_name in patterns_in_cat:
                    detected_categories.add(cat)
                    break

        return len(detected_categories) >= 2
