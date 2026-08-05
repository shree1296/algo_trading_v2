"""Unit tests for Layer 5 Scanner business logic parity."""

import pytest
from backend_v2.layer5_scanners.scanner_enhancer import ScannerEnhancer, PatternMatcher


class TestScannerEnhancer:
    """Test scanner enhancement with pattern and risk insights."""

    def test_enhancer_initialization(self):
        """Test scanner enhancer initialization."""
        enhancer = ScannerEnhancer()
        assert enhancer.evolved_weights is not None
        assert "pcr" in enhancer.evolved_weights
        assert "momentum" in enhancer.evolved_weights

    def test_enhance_candidate_basic(self):
        """Test basic candidate enhancement."""
        enhancer = ScannerEnhancer()
        
        candidate = {
            "symbol": "NIFTY25000CE",
            "score": 75.0,
            "reason": "Momentum burst detected",
            "metadata": {"scanner_name": "momentum_burst"}
        }
        
        feature_vector = {
            "symbol": "NIFTY25000CE",
            "sentiment_score": 0.70,
            "price_acceleration": 100.0,
            "max_pain_distance_pct": 0.05,
            "feature_strength": 0.75,
            "spread_pct": 1.5,
            "volatility_pct": 25.0,
            "atm_concentration": 0.65,
            "long_oi_pct": 0.60,
            "short_oi_pct": 0.40,
            "gamma_exposure_pct": 0.30,
        }
        
        enhanced = enhancer.enhance_candidate(candidate, feature_vector)
        
        assert "patterns" in enhanced
        assert "risks" in enhanced
        assert "contribution_breakdown" in enhanced
        assert "score" in enhanced
        assert "pattern_boost" in enhanced
        assert "risk_reduction" in enhanced
        assert "filtered" in enhanced

    def test_pattern_boost_momentum_burst(self):
        """Test pattern boost calculation for momentum scanner."""
        patterns = [
            {"pattern": "Strong Momentum", "confidence": 0.85, "behavior": "breakout_tendency"}
        ]
        
        boost = ScannerEnhancer._calculate_pattern_boost("momentum_burst", patterns)
        
        assert boost > 0  # Should have positive boost
        assert boost <= 25.0  # Should not exceed max

    def test_pattern_boost_multiple_patterns(self):
        """Test pattern boost with multiple aligned patterns."""
        patterns = [
            {"pattern": "Strong Momentum", "confidence": 0.85, "behavior": "breakout_tendency"},
            {"pattern": "Moderate Momentum", "confidence": 0.75, "behavior": "trending"}
        ]
        
        boost = ScannerEnhancer._calculate_pattern_boost("momentum_burst", patterns)
        
        assert boost > 0  # Should have positive boost
        # Multiple patterns should increase boost
        boost_single = ScannerEnhancer._calculate_pattern_boost("momentum_burst", patterns[:1])
        assert boost > boost_single or boost == boost_single

    def test_pattern_boost_no_match(self):
        """Test pattern boost when patterns don't match scanner."""
        patterns = [
            {"pattern": "Volatility Squeeze", "confidence": 0.80, "behavior": "breakout_imminent"}
        ]
        
        boost = ScannerEnhancer._calculate_pattern_boost("momentum_burst", patterns)
        
        assert boost == 0.0  # No matching patterns

    def test_pattern_boost_no_patterns(self):
        """Test pattern boost with no patterns."""
        boost = ScannerEnhancer._calculate_pattern_boost("momentum_burst", [])
        
        assert boost == 0.0

    def test_risk_reduction_high_severity(self):
        """Test risk reduction for high severity risks."""
        risks = [
            {"type": "LIQUIDITY_RISK", "severity": "HIGH", "reason": "Wide spreads"}
        ]
        
        reduction = ScannerEnhancer._calculate_risk_reduction(risks)
        
        assert reduction > 0  # Should reduce score
        assert reduction == 15.0  # HIGH should be -15

    def test_risk_reduction_medium_severity(self):
        """Test risk reduction for medium severity risks."""
        risks = [
            {"type": "LIQUIDITY_RISK", "severity": "MEDIUM", "reason": "Moderate spreads"}
        ]
        
        reduction = ScannerEnhancer._calculate_risk_reduction(risks)
        
        assert reduction > 0  # Should reduce score
        assert reduction == 8.0  # MEDIUM should be -8

    def test_risk_reduction_multiple_risks(self):
        """Test risk reduction accumulates for multiple risks."""
        risks = [
            {"type": "LIQUIDITY_RISK", "severity": "HIGH", "reason": "Wide spreads"},
            {"type": "VOLATILITY_RISK", "severity": "MEDIUM", "reason": "Extreme volatility"}
        ]
        
        reduction = ScannerEnhancer._calculate_risk_reduction(risks)
        
        expected = 15.0 + 8.0  # HIGH + MEDIUM
        assert reduction == expected

    def test_risk_reduction_capped(self):
        """Test risk reduction is capped at -50."""
        risks = [
            {"type": "LIQUIDITY_RISK", "severity": "HIGH", "reason": "Wide spreads"},
            {"type": "VOLATILITY_RISK", "severity": "HIGH", "reason": "Extreme volatility"},
            {"type": "CONCENTRATION_RISK", "severity": "HIGH", "reason": "Heavy concentration"},
            {"type": "GAP_RISK", "severity": "HIGH", "reason": "Large gap"},
        ]
        
        reduction = ScannerEnhancer._calculate_risk_reduction(risks)
        
        assert reduction <= 50.0  # Should not exceed cap

    def test_contribution_weight_momentum(self):
        """Test contribution weight for momentum scanner."""
        breakdown = {
            "contributions": {
                "momentum_component": {"value": 0.8},
                "feature_strength": 0.75,
            },
            "feature_strength": 0.75,
        }
        
        weight = ScannerEnhancer._calculate_contribution_weight(breakdown, "momentum_burst")
        
        assert 0.8 <= weight <= 1.2  # Should be within multiplier range
        assert weight > 1.0  # Should boost strong momentum

    def test_contribution_weight_mean_reversion(self):
        """Test contribution weight for mean reversion scanner."""
        breakdown = {
            "contributions": {
                "max_pain_component": {"value": 0.9},
            },
            "feature_strength": 0.75,
        }
        
        weight = ScannerEnhancer._calculate_contribution_weight(breakdown, "mean_reversion")
        
        assert 0.8 <= weight <= 1.2
        assert weight > 1.0  # Strong max pain proximity

    def test_contribution_weight_no_breakdown(self):
        """Test contribution weight defaults to 1.0 without breakdown."""
        weight = ScannerEnhancer._calculate_contribution_weight({}, "momentum_burst")
        
        assert weight == 1.0  # No adjustment

    def test_adjusted_score_calculation(self):
        """Test final adjusted score calculation."""
        original = 75.0
        pattern_boost = 10.0
        risk_reduction = 5.0
        contribution_weight = 1.1
        
        adjusted = ScannerEnhancer._calculate_adjusted_score(
            original, pattern_boost, risk_reduction, contribution_weight
        )
        
        expected = (original * contribution_weight) + pattern_boost - risk_reduction
        assert adjusted == pytest.approx(expected, 0.01)

    def test_should_filter_multiple_high_risks(self):
        """Test filtering for multiple high severity risks."""
        risks = [
            {"type": "LIQUIDITY_RISK", "severity": "HIGH"},
            {"type": "VOLATILITY_RISK", "severity": "HIGH"}
        ]
        
        should_filter = ScannerEnhancer._should_filter_candidate(risks, 80.0)
        
        assert should_filter is True

    def test_should_filter_critical_liquidity_risk(self):
        """Test filtering for critical liquidity risk."""
        risks = [
            {"type": "LIQUIDITY_RISK", "severity": "HIGH"}
        ]
        
        should_filter = ScannerEnhancer._should_filter_candidate(risks, 80.0)
        
        assert should_filter is True

    def test_should_filter_low_score(self):
        """Test filtering when score drops below threshold."""
        risks = []
        
        should_filter = ScannerEnhancer._should_filter_candidate(risks, 45.0)
        
        assert should_filter is True

    def test_should_not_filter_good_candidate(self):
        """Test good candidate is not filtered."""
        risks = [
            {"type": "VOLATILITY_RISK", "severity": "MEDIUM"}
        ]
        
        should_filter = ScannerEnhancer._should_filter_candidate(risks, 70.0)
        
        assert should_filter is False

    def test_enhancement_explanation_generation(self):
        """Test enhancement explanation is generated correctly."""
        patterns = [
            {"pattern": "Strong Momentum", "confidence": 0.85}
        ]
        risks = [
            {"type": "LIQUIDITY_RISK", "severity": "MEDIUM"}
        ]
        
        explanation = ScannerEnhancer._build_enhancement_explanation(
            75.0, 78.0, 10.0, 5.0, 1.1, patterns, risks
        )
        
        assert "summary" in explanation
        assert "score_change" in explanation
        assert explanation["score_change"] == pytest.approx(3.0, 0.01)

    def test_full_enhancement_pipeline(self):
        """Test complete enhancement pipeline."""
        enhancer = ScannerEnhancer()
        
        candidate = {
            "symbol": "NIFTY25000CE",
            "score": 75.0,
            "reason": "Momentum detected",
            "metadata": {"scanner_name": "momentum_burst"}
        }
        
        feature_vector = {
            "symbol": "NIFTY25000CE",
            "sentiment_score": 0.75,
            "price_acceleration": 120.0,  # Strong momentum
            "max_pain_distance_pct": 0.02,
            "feature_strength": 0.80,
            "spread_pct": 1.2,  # Good liquidity
            "volatility_pct": 28.0,
            "atm_concentration": 0.60,
            "long_oi_pct": 0.65,
            "short_oi_pct": 0.35,
            "gamma_exposure_pct": 0.35,
        }
        
        enhanced = enhancer.enhance_candidate(candidate, feature_vector)
        
        # Strong momentum should boost score
        assert enhanced["score"] >= candidate["score"]
        # Good patterns should be detected
        assert len(enhanced["patterns"]) > 0
        # Should not be filtered
        assert enhanced["filtered"] is False
        # Enhancement explanation provided
        assert "enhancement_explanation" in enhanced


class TestPatternMatcher:
    """Test pattern matcher for scanner alignment."""

    def test_pattern_matches_momentum(self):
        """Test pattern matching for momentum scanner."""
        patterns = [
            {"pattern": "Strong Momentum", "confidence": 0.85},
            {"pattern": "Volatility Expansion", "confidence": 0.70}
        ]
        
        matches = PatternMatcher.get_pattern_matches("momentum_burst", patterns)
        
        assert len(matches) == 1
        assert matches[0]["pattern"] == "Strong Momentum"

    def test_pattern_matches_mean_reversion(self):
        """Test pattern matching for mean reversion scanner."""
        patterns = [
            {"pattern": "Magnet Near Spot", "confidence": 0.90},
            {"pattern": "Volatility Squeeze", "confidence": 0.75}
        ]
        
        matches = PatternMatcher.get_pattern_matches("mean_reversion", patterns)
        
        assert len(matches) == 1
        assert matches[0]["pattern"] == "Magnet Near Spot"

    def test_pattern_matches_none(self):
        """Test pattern matching with no aligned patterns."""
        patterns = [
            {"pattern": "Volatility Expansion", "confidence": 0.70}
        ]
        
        matches = PatternMatcher.get_pattern_matches("mean_reversion", patterns)
        
        assert len(matches) == 0

    def test_multi_pattern_confirmation_yes(self):
        """Test multi-pattern confirmation detection."""
        patterns = [
            {"pattern": "Strong Momentum", "confidence": 0.85},
            {"pattern": "Magnet Near Spot", "confidence": 0.75}
        ]
        
        has_confirmation = PatternMatcher.has_multi_pattern_confirmation(patterns)
        
        assert has_confirmation is True

    def test_multi_pattern_confirmation_no(self):
        """Test multi-pattern confirmation with single pattern."""
        patterns = [
            {"pattern": "Strong Momentum", "confidence": 0.85}
        ]
        
        has_confirmation = PatternMatcher.has_multi_pattern_confirmation(patterns)
        
        assert has_confirmation is False

    def test_multi_pattern_confirmation_same_category(self):
        """Test multi-pattern confirmation with same category patterns."""
        patterns = [
            {"pattern": "Strong Momentum", "confidence": 0.85},
            {"pattern": "Moderate Momentum", "confidence": 0.75}
        ]
        
        has_confirmation = PatternMatcher.has_multi_pattern_confirmation(patterns)
        
        assert has_confirmation is False  # Same category


class TestScannerEnhancerIntegration:
    """Integration tests for scanner enhancement."""

    def test_enhance_bullish_momentum_candidate(self):
        """Test enhancement of bullish momentum candidate."""
        enhancer = ScannerEnhancer()
        
        candidate = {
            "symbol": "NIFTY25100CE",
            "score": 78.0,
            "reason": "Momentum burst",
            "metadata": {"scanner_name": "momentum_burst"}
        }
        
        feature_vector = {
            "symbol": "NIFTY25100CE",
            "sentiment_score": 0.80,
            "price_acceleration": 150.0,
            "max_pain_distance_pct": 0.08,
            "feature_strength": 0.85,
            "spread_pct": 1.0,
            "volatility_pct": 32.0,
            "atm_concentration": 0.55,
            "long_oi_pct": 0.70,
            "short_oi_pct": 0.30,
            "gamma_exposure_pct": 0.40,
            "regime": "MOMENTUM_BULL",
        }
        
        enhanced = enhancer.enhance_candidate(candidate, feature_vector)
        
        # Should get boosted
        assert enhanced["score"] > candidate["score"]
        # Patterns should be detected
        assert len(enhanced["patterns"]) >= 1
        # Should have positive pattern boost
        assert enhanced["pattern_boost"] > 0
        # Low risks expected
        assert len([r for r in enhanced["risks"] if r["severity"] == "HIGH"]) == 0

    def test_enhance_risky_candidate(self):
        """Test enhancement of risky candidate."""
        enhancer = ScannerEnhancer()
        
        candidate = {
            "symbol": "NIFTY25000CE",
            "score": 72.0,
            "reason": "Scanner signal",
            "metadata": {"scanner_name": "gamma_squeeze"}
        }
        
        feature_vector = {
            "symbol": "NIFTY25000CE",
            "sentiment_score": 0.50,
            "price_acceleration": 30.0,
            "max_pain_distance_pct": 0.55,  # Large gap
            "feature_strength": 0.40,
            "spread_pct": 4.0,  # Wide spread
            "volatility_pct": 70.0,  # Extreme volatility
            "atm_concentration": 0.85,
            "long_oi_pct": 0.50,
            "short_oi_pct": 0.50,
            "gamma_exposure_pct": 0.15,
        }
        
        enhanced = enhancer.enhance_candidate(candidate, feature_vector)
        
        # Should get reduced due to risks
        assert enhanced["score"] < candidate["score"]
        # Should have significant risk reduction
        assert enhanced["risk_reduction"] > 10.0
        # May be filtered if too many high risks
        # (depends on risk combination and score)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
