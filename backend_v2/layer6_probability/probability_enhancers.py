"""Risk adjustment engine for Layer 6 probability."""

from __future__ import annotations

from typing import Any


def _normalize_patterns(patterns: Any) -> tuple[list[dict[str, Any]], list[str]]:
    """Normalize a heterogeneous ``patterns`` list into (dict_patterns, names).

    ``patterns`` may be a list of dicts (``[{"pattern": "...", "confidence": n}]``)
    or a list of plain string names. Both shapes are consumed across Layer 6.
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


class RiskAdjustmentEngine:
    """Apply risk-based probability discount to probability scores."""

    def __init__(self) -> None:
        self.high_risk_discount = 0.15  # -15% for HIGH severity
        self.medium_risk_discount = 0.08  # -8% for MEDIUM severity
        self.max_discount = 0.50  # Cap at -50%

    def adjust_probability(self, candidate: dict[str, Any], base_probability: float) -> tuple[float, float]:
        """Apply risk discount to probability.

        Args:
            candidate: Candidate dict with metadata containing risks
            base_probability: Base probability before adjustment

        Returns:
            (adjusted_probability, discount_applied)
        """
        risks = candidate.get("metadata", {}).get("risks", []) if isinstance(candidate.get("metadata"), dict) else []

        discount = self._calculate_risk_discount(risks)

        adjusted = base_probability * (1.0 - discount)

        return min(100.0, max(0.0, adjusted)), discount

    def _calculate_risk_discount(self, risks: list[dict]) -> float:
        """Calculate total risk discount from risk list.

        HIGH severity: -15% per risk
        MEDIUM severity: -8% per risk
        Capped at -50% maximum
        """
        if not risks:
            return 0.0

        total_discount = 0.0

        for risk in risks:
            severity = risk.get("severity", "LOW").upper()

            if severity == "HIGH":
                total_discount += self.high_risk_discount
            elif severity == "MEDIUM":
                total_discount += self.medium_risk_discount
            # LOW severity: no discount

        # Cap at maximum
        return min(self.max_discount, total_discount)


class RegimeAnalyzer:
    """Analyze and apply regime-based probability adjustments."""

    def __init__(self) -> None:
        self.momentum_bull_bonus = 0.15  # +15% for MOMENTUM_BULL regime
        self.momentum_bear_penalty = -0.10  # -10% for MOMENTUM_BEAR regime
        self.reversion_bonus = 0.12  # +12% for MEAN_REVERSION regime
        self.volatility_spike_bonus = 0.10  # +10% for VOLATILITY_SPIKE regime
        self.consolidation_penalty = -0.05  # -5% for CONSOLIDATION regime

    def analyze_and_adjust(self, candidate: dict[str, Any], pattern_type: str) -> tuple[str, float]:
        """Analyze regime and return adjustment factor.

        Args:
            candidate: Candidate dict with metadata
            pattern_type: Detected pattern type (momentum, reversion, volatility, none)

        Returns:
            (regime_name, adjustment_factor)
        """
        # Infer regime from pattern type
        inferred_regime = self._infer_regime_from_pattern(pattern_type, candidate)

        # Calculate adjustment
        adjustment = self._get_regime_adjustment(inferred_regime, pattern_type)

        # Apply time decay adjustment
        time_decay_adj = self._calculate_time_decay_adjustment(candidate)

        return inferred_regime, adjustment + time_decay_adj

    def _infer_regime_from_pattern(self, pattern_type: str, candidate: dict) -> str:
        """Infer market regime from pattern type."""
        if pattern_type == "momentum":
            return "MOMENTUM_TREND"
        elif pattern_type == "reversion":
            return "MEAN_REVERSION"
        elif pattern_type == "volatility":
            patterns = candidate.get("metadata", {}).get("patterns", []) if isinstance(candidate.get("metadata"), dict) else []
            _, pattern_names = _normalize_patterns(patterns)
            if any("Expansion" in n for n in pattern_names):
                return "VOLATILITY_SPIKE"
            elif any("Squeeze" in n for n in pattern_names):
                return "CONSOLIDATION"

        return "NEUTRAL"

    def _get_regime_adjustment(self, regime: str, pattern_type: str) -> float:
        """Get probability adjustment for regime."""
        if regime == "MOMENTUM_TREND":
            return self.momentum_bull_bonus if pattern_type == "momentum" else self.momentum_bear_penalty
        elif regime == "MEAN_REVERSION":
            return self.reversion_bonus if pattern_type == "reversion" else 0.0
        elif regime == "VOLATILITY_SPIKE":
            return self.volatility_spike_bonus if pattern_type == "volatility" else 0.0
        elif regime == "CONSOLIDATION":
            return self.consolidation_penalty if pattern_type == "volatility" else 0.0
        else:
            return 0.0

    def _calculate_time_decay_adjustment(self, candidate: dict) -> float:
        """Calculate time decay adjustment based on days to expiry.

        Days to expiry < 3: -10%
        Days to expiry 3-7: -5%
        Days to expiry 7-14: ±0%
        Days to expiry > 14: +5%
        """
        metadata = candidate.get("metadata", {}) if isinstance(candidate.get("metadata"), dict) else {}

        # Try to extract days to expiry from various sources
        dte = metadata.get("days_to_expiry")
        if not isinstance(dte, (int, float)):
            dte = metadata.get("dte")
        if not isinstance(dte, (int, float)):
            # Parse from symbol if available (e.g., NIFTY25JAN26 → extract date)
            symbol = candidate.get("symbol", "")
            # For now, assume neutral if not available
            return 0.0

        dte = float(dte)

        if dte < 3:
            return -0.10
        elif dte < 7:
            return -0.05
        elif dte <= 14:
            return 0.0
        else:
            return 0.05


class PatternConfidenceBooster:
    """Apply multi-pattern confidence boost to probability."""

    def __init__(self) -> None:
        self.two_category_bonus = 0.15  # +15% for 2 different categories
        self.three_category_bonus = 0.25  # +25% for 3+ different categories

    def boost_confidence(self, candidate: dict[str, Any]) -> tuple[float, str]:
        """Calculate confidence boost from multi-pattern confirmation.

        Args:
            candidate: Candidate dict with patterns in metadata

        Returns:
            (boost_factor, boost_explanation)
        """
        # Normalize patterns to canonical dict form so both raw string and
        # dict shapes are handled uniformly.
        patterns, _ = _normalize_patterns(
            candidate.get("metadata", {}).get("patterns", []) if isinstance(candidate.get("metadata"), dict) else []
        )

        if len(patterns) < 2:
            return 1.0, "single_pattern"

        # Categorize patterns
        categories = self._categorize_patterns(patterns)
        unique_categories = len(set(categories.values()))

        # Calculate boost
        if unique_categories >= 3:
            boost = self.three_category_bonus
            explanation = "multi_pattern_3+"
        elif unique_categories == 2:
            boost = self.two_category_bonus
            explanation = "multi_pattern_2"
        else:
            boost = 0.0
            explanation = "same_category"

        # Weight by minimum pattern confidence
        if patterns:
            min_confidence = min([p.get("confidence", 0.0) or 0.0 for p in patterns])
            boost = boost * min_confidence

        return 1.0 + boost, explanation

    def _categorize_patterns(self, patterns: list[dict]) -> dict[str, str]:
        """Categorize each pattern into category."""
        categories = {}

        for i, pattern in enumerate(patterns):
            name = pattern.get("pattern", "")

            if any(kw in name for kw in ["Momentum", "Breakout"]):
                categories[i] = "momentum"
            elif any(kw in name for kw in ["Magnet", "Reversal", "PCR"]):
                categories[i] = "reversion"
            elif any(kw in name for kw in ["Volatility", "Gamma", "Squeeze", "Expansion"]):
                categories[i] = "volatility"
            elif any(kw in name for kw in ["Flow", "Positioning"]):
                categories[i] = "flow"
            else:
                categories[i] = "other"

        return categories


class EdgeCaseHandler:
    """Handle edge cases for probability calculation."""

    def __init__(self) -> None:
        self.itm_adjustment = 0.10  # +10% for ITM
        self.otm_adjustment = -0.10  # -10% for OTM (time decay)
        self.concentration_penalty = -0.05  # -5% for high concentration

    def handle_edge_cases(self, candidate: dict[str, Any]) -> float:
        """Apply edge case adjustments to probability.

        Args:
            candidate: Candidate dict with symbol and metadata

        Returns:
            adjustment_factor
        """
        adjustment = 0.0

        # Check for concentration edge case
        risks = candidate.get("metadata", {}).get("risks", []) if isinstance(candidate.get("metadata"), dict) else []
        concentration_risks = [r for r in risks if r.get("type") == "CONCENTRATION_RISK" and r.get("severity") == "HIGH"]

        if concentration_risks:
            adjustment += self.concentration_penalty

        # Note: Moneyness-based adjustment would require symbol parsing and spot price
        # For now, this is handled by the specific scanner logic

        return adjustment

