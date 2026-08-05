"""Unit tests for Layer 4 Feature Engineering business logic parity."""

import pytest
from datetime import datetime
from backend_v2.layer4_features.feature_engine import FeatureEngine


class TestContributionBreakdown:
    """Test contribution breakdown calculation with evolved weights."""

    def test_contribution_breakdown_basic(self):
        """Test basic contribution breakdown structure."""
        vector = {
            "sentiment_score": 0.65,
            "long_oi_pct": 0.55,
            "short_oi_pct": 0.45,
            "gamma_exposure_pct": 0.30,
            "price_acceleration": 85.0,
            "max_pain_distance_pct": 0.05,
            "feature_strength": 0.72,
            "regime_adjusted_score": 0.68,
            "spread_pct": 1.2,
            "atm_concentration": 0.65,
        }
        
        breakdown = FeatureEngine.get_contribution_breakdown(vector)
        
        assert "contributions" in breakdown
        assert "top_positive_drivers" in breakdown
        assert "top_negative_drivers" in breakdown
        assert "matched_patterns" in breakdown
        assert "identified_risks" in breakdown
        assert "overall_contribution" in breakdown
        assert "feature_strength" in breakdown
        assert "regime_adjusted_score" in breakdown

    def test_contribution_breakdown_with_custom_weights(self):
        """Test contribution breakdown with custom evolved weights."""
        vector = {
            "sentiment_score": 0.75,
            "long_oi_pct": 0.6,
            "short_oi_pct": 0.4,
            "gamma_exposure_pct": 0.35,
            "price_acceleration": 100.0,
            "max_pain_distance_pct": 0.02,
            "feature_strength": 0.80,
            "regime_adjusted_score": 0.75,
        }
        
        custom_weights = {
            "pcr": 0.25,
            "flow": 0.20,
            "gamma": 0.30,
            "momentum": 0.15,
            "max_pain": 0.10
        }
        
        breakdown = FeatureEngine.get_contribution_breakdown(vector, None, custom_weights)
        
        # Verify custom weights are used
        assert breakdown["contributions"]["sentiment_component"]["weight"] == 0.25
        assert breakdown["contributions"]["flow_component"]["weight"] == 0.20
        assert breakdown["contributions"]["gamma_component"]["weight"] == 0.30

    def test_contribution_components_normalized(self):
        """Test that contribution components are properly normalized."""
        vector = {
            "sentiment_score": 0.5,
            "long_oi_pct": 0.50,
            "short_oi_pct": 0.50,
            "gamma_exposure_pct": 0.25,
            "price_acceleration": 0.0,
            "max_pain_distance_pct": 0.10,
            "feature_strength": 0.50,
            "regime_adjusted_score": 0.50,
        }
        
        breakdown = FeatureEngine.get_contribution_breakdown(vector)
        
        # All components should have value and weight
        for component in breakdown["contributions"].values():
            assert "value" in component
            assert "weight" in component
            assert "weighted" in component
            assert isinstance(component["weight"], float)
            assert 0 <= component["weight"] <= 1

    def test_top_positive_drivers_identified(self):
        """Test identification of top positive drivers."""
        vector = {
            "sentiment_score": 0.9,  # Strong positive
            "long_oi_pct": 0.70,
            "short_oi_pct": 0.30,
            "gamma_exposure_pct": 0.85,  # Strong positive
            "price_acceleration": 150.0,
            "max_pain_distance_pct": 0.01,  # Strong positive
            "feature_strength": 0.85,
            "regime_adjusted_score": 0.80,
        }
        
        breakdown = FeatureEngine.get_contribution_breakdown(vector)
        
        assert len(breakdown["top_positive_drivers"]) > 0
        for driver in breakdown["top_positive_drivers"]:
            assert "component" in driver
            assert "contribution" in driver
            assert driver["contribution"] > 0

    def test_top_negative_drivers_identified(self):
        """Test identification of top negative drivers."""
        vector = {
            "sentiment_score": 0.2,
            "long_oi_pct": 0.30,
            "short_oi_pct": 0.70,
            "gamma_exposure_pct": 0.05,
            "price_acceleration": -120.0,
            "max_pain_distance_pct": 0.50,
            "feature_strength": 0.25,
            "regime_adjusted_score": 0.22,
        }
        
        breakdown = FeatureEngine.get_contribution_breakdown(vector)
        
        assert len(breakdown["top_negative_drivers"]) > 0


class TestPatternDetection:
    """Test pattern detection logic."""

    def test_strong_momentum_pattern(self):
        """Test detection of strong momentum pattern."""
        vector = {
            "price_acceleration": 150.0,
            "max_pain_distance_pct": 0.30,
            "long_oi_pct": 0.50,
            "short_oi_pct": 0.50,
            "volatility_pct": 30.0,
        }
        
        patterns = FeatureEngine._detect_patterns(vector, {})
        
        assert any(p["pattern"] == "Strong Momentum" for p in patterns)
        momentum_pattern = [p for p in patterns if p["pattern"] == "Strong Momentum"][0]
        assert 0 <= momentum_pattern["confidence"] <= 1
        assert momentum_pattern["behavior"] == "breakout_tendency"

    def test_moderate_momentum_pattern(self):
        """Test detection of moderate momentum pattern."""
        vector = {
            "price_acceleration": 60.0,
            "max_pain_distance_pct": 0.20,
            "long_oi_pct": 0.50,
            "short_oi_pct": 0.50,
            "volatility_pct": 25.0,
        }
        
        patterns = FeatureEngine._detect_patterns(vector, {})
        
        assert any(p["pattern"] == "Moderate Momentum" for p in patterns)

    def test_magnet_near_spot_pattern(self):
        """Test detection of magnet near spot pattern."""
        vector = {
            "price_acceleration": 0.0,
            "max_pain_distance_pct": 0.02,
            "long_oi_pct": 0.50,
            "short_oi_pct": 0.50,
            "volatility_pct": 15.0,
        }
        
        patterns = FeatureEngine._detect_patterns(vector, {})
        
        assert any(p["pattern"] == "Magnet Near Spot" for p in patterns)
        magnet_pattern = [p for p in patterns if p["pattern"] == "Magnet Near Spot"][0]
        assert magnet_pattern["behavior"] == "mean_reversion"

    def test_volatility_expansion_pattern(self):
        """Test detection of volatility expansion pattern."""
        vector = {
            "price_acceleration": 50.0,
            "max_pain_distance_pct": 0.15,
            "long_oi_pct": 0.50,
            "short_oi_pct": 0.50,
            "volatility_pct": 55.0,
        }
        
        patterns = FeatureEngine._detect_patterns(vector, {})
        
        assert any(p["pattern"] == "Volatility Expansion" for p in patterns)

    def test_bullish_flow_imbalance_pattern(self):
        """Test detection of bullish flow imbalance pattern."""
        vector = {
            "price_acceleration": 30.0,
            "max_pain_distance_pct": 0.20,
            "long_oi_pct": 0.70,
            "short_oi_pct": 0.30,
            "volatility_pct": 20.0,
        }
        
        patterns = FeatureEngine._detect_patterns(vector, {})
        
        assert any("Bullish Flow Imbalance" in p["pattern"] for p in patterns)

    def test_squeeze_pattern(self):
        """Test detection of volatility squeeze pattern."""
        vector = {
            "price_acceleration": 10.0,
            "max_pain_distance_pct": 0.08,
            "long_oi_pct": 0.50,
            "short_oi_pct": 0.50,
            "volatility_pct": 12.0,
        }
        
        patterns = FeatureEngine._detect_patterns(vector, {})
        
        assert any(p["pattern"] == "Volatility Squeeze" for p in patterns)
        squeeze_pattern = [p for p in patterns if p["pattern"] == "Volatility Squeeze"][0]
        assert squeeze_pattern["behavior"] == "breakout_imminent"


class TestRiskDetection:
    """Test risk identification logic."""

    def test_high_liquidity_risk(self):
        """Test detection of high liquidity risk."""
        vector = {
            "spread_pct": 4.0,
            "max_pain_distance_pct": 0.20,
            "volatility_pct": 20.0,
        }
        
        risks = FeatureEngine._detect_risks(vector, {})
        
        assert any(r["type"] == "LIQUIDITY_RISK" and r["severity"] == "HIGH" for r in risks)

    def test_medium_liquidity_risk(self):
        """Test detection of medium liquidity risk."""
        vector = {
            "spread_pct": 2.0,
            "max_pain_distance_pct": 0.20,
            "volatility_pct": 20.0,
        }
        
        risks = FeatureEngine._detect_risks(vector, {})
        
        assert any(r["type"] == "LIQUIDITY_RISK" and r["severity"] == "MEDIUM" for r in risks)

    def test_high_gap_risk(self):
        """Test detection of high gap risk."""
        vector = {
            "spread_pct": 1.0,
            "max_pain_distance_pct": 0.60,
            "volatility_pct": 20.0,
        }
        
        risks = FeatureEngine._detect_risks(vector, {})
        
        assert any(r["type"] == "GAP_RISK" and r["severity"] == "HIGH" for r in risks)

    def test_high_volatility_risk(self):
        """Test detection of high volatility risk."""
        vector = {
            "spread_pct": 1.0,
            "max_pain_distance_pct": 0.20,
            "volatility_pct": 70.0,
        }
        
        risks = FeatureEngine._detect_risks(vector, {})
        
        assert any(r["type"] == "VOLATILITY_RISK" and r["severity"] == "HIGH" for r in risks)

    def test_low_volatility_risk(self):
        """Test detection of low volatility risk."""
        vector = {
            "spread_pct": 1.0,
            "max_pain_distance_pct": 0.20,
            "volatility_pct": 5.0,
        }
        
        risks = FeatureEngine._detect_risks(vector, {})
        
        assert any(r["type"] == "VOLATILITY_RISK" and r["severity"] == "MEDIUM" for r in risks)

    def test_concentration_risk(self):
        """Test detection of concentration risk."""
        vector = {
            "spread_pct": 1.0,
            "max_pain_distance_pct": 0.20,
            "volatility_pct": 20.0,
            "atm_concentration": 0.90,
        }
        
        risks = FeatureEngine._detect_risks(vector, {})
        
        assert any(r["type"] == "CONCENTRATION_RISK" for r in risks)


class TestExplanationGeneration:
    """Test detailed explanation generation."""

    def test_explanation_with_breakdown_structure(self):
        """Test that explanation includes all required fields."""
        vector = {
            "sentiment_score": 0.70,
            "long_oi_pct": 0.60,
            "short_oi_pct": 0.40,
            "gamma_exposure_pct": 0.35,
            "price_acceleration": 100.0,
            "max_pain_distance_pct": 0.05,
            "feature_strength": 0.75,
            "regime_adjusted_score": 0.70,
            "spread_pct": 1.5,
            "atm_concentration": 0.70,
            "volatility_pct": 25.0,
            "feature_explanation": {"summary": "Test", "drivers": []},
        }
        
        explanation = FeatureEngine.get_explanation_with_breakdown(vector)
        
        assert "summary" in explanation
        assert "drivers" in explanation
        assert "breakdown" in explanation
        assert "complexity" in explanation
        assert explanation["complexity"] in ["detailed", "moderate"]

    def test_explanation_includes_patterns_and_risks(self):
        """Test that explanation includes detected patterns and risks."""
        vector = {
            "sentiment_score": 0.70,
            "long_oi_pct": 0.60,
            "short_oi_pct": 0.40,
            "gamma_exposure_pct": 0.35,
            "price_acceleration": 120.0,  # Will trigger momentum pattern
            "max_pain_distance_pct": 0.05,
            "feature_strength": 0.75,
            "regime_adjusted_score": 0.70,
            "spread_pct": 4.0,  # Will trigger liquidity risk
            "atm_concentration": 0.70,
            "volatility_pct": 25.0,
            "feature_explanation": {"summary": "Test", "drivers": []},
        }
        
        explanation = FeatureEngine.get_explanation_with_breakdown(vector)
        
        # Summary should mention patterns and risks
        summary = explanation["summary"]
        assert "pattern" in summary.lower() or "Strength" in summary or "Regime" in summary
        assert "Risk" in summary or "detected" in summary.lower()

    def test_explanation_handles_missing_data(self):
        """Test that explanation handles missing feature data gracefully."""
        vector = {
            "sentiment_score": 0.50,
            "feature_strength": 0.50,
            "regime_adjusted_score": 0.50,
            "feature_explanation": {"summary": "", "drivers": []},
        }
        
        explanation = FeatureEngine.get_explanation_with_breakdown(vector)
        
        assert explanation is not None
        assert "summary" in explanation
        assert "breakdown" in explanation


class TestFeatureEngineeringIntegration:
    """Integration tests for complete feature engineering pipeline."""

    def test_contribution_breakdown_with_all_features(self):
        """Test contribution breakdown with a realistic full feature vector."""
        vector = {
            "sentiment_score": 0.68,
            "long_oi_pct": 0.58,
            "short_oi_pct": 0.42,
            "gamma_exposure_pct": 0.32,
            "price_acceleration": 95.0,
            "max_pain_distance_pct": 0.08,
            "feature_strength": 0.72,
            "regime_adjusted_score": 0.68,
            "spread_pct": 1.8,
            "atm_concentration": 0.68,
            "volatility_pct": 28.0,
            "ema_12": 1234.5,
            "rsi_14": 65.0,
            "atr_14": 12.3,
            "macd_line": 0.5,
            "vwap": 1235.0,
            "call_oi": 500000,
            "put_oi": 600000,
            "call_volume": 100000,
            "put_volume": 120000,
        }
        
        breakdown = FeatureEngine.get_contribution_breakdown(vector)
        explanation = FeatureEngine.get_explanation_with_breakdown(vector)
        
        # Verify breakdown has all components
        assert len(breakdown["contributions"]) >= 5
        assert len(breakdown["matched_patterns"]) >= 0
        assert len(breakdown["identified_risks"]) >= 0
        
        # Verify explanation is comprehensive
        assert len(explanation["summary"]) > 20
        assert "breakdown" in explanation
        assert breakdown["overall_contribution"] > 0

    def test_evolution_from_legacy_to_v2(self):
        """Test that new implementation maintains legacy business logic while adding new features."""
        # Legacy behavior: sentiment-driven signal
        vector_bullish = {
            "sentiment_score": 0.80,
            "long_oi_pct": 0.65,
            "short_oi_pct": 0.35,
            "gamma_exposure_pct": 0.40,
            "price_acceleration": 110.0,
            "max_pain_distance_pct": 0.03,
            "feature_strength": 0.80,
            "regime_adjusted_score": 0.78,
            "spread_pct": 1.2,
            "atm_concentration": 0.60,
            "volatility_pct": 22.0,
        }
        
        breakdown_bullish = FeatureEngine.get_contribution_breakdown(vector_bullish)
        
        # Bullish vector should have high feature strength
        assert breakdown_bullish["feature_strength"] >= 0.75
        assert len(breakdown_bullish["top_positive_drivers"]) >= 1
        
        # Bearish behavior
        vector_bearish = {
            "sentiment_score": 0.25,
            "long_oi_pct": 0.35,
            "short_oi_pct": 0.65,
            "gamma_exposure_pct": 0.15,
            "price_acceleration": -100.0,
            "max_pain_distance_pct": 0.40,
            "feature_strength": 0.30,
            "regime_adjusted_score": 0.28,
            "spread_pct": 2.5,
            "atm_concentration": 0.70,
            "volatility_pct": 35.0,
        }
        
        breakdown_bearish = FeatureEngine.get_contribution_breakdown(vector_bearish)
        
        # Bearish vector should have low feature strength
        assert breakdown_bearish["feature_strength"] <= 0.35


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
