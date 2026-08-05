from __future__ import annotations

from typing import Any


class WeightOptimizer:
    """Recommend scanner, feature, regime, and confidence weight updates."""

    def optimize(self, analytics: dict[str, Any], patterns: list[dict[str, Any]]) -> dict[str, Any]:
        scanner_metrics = analytics.get("scanner_metrics", {}) if isinstance(analytics, dict) else {}
        # Incorporate Layer12 discovered patterns as a confidence bonus per scanner
        pattern_bonus: dict[str, float] = {}
        for pattern in patterns or []:
            if not isinstance(pattern, dict):
                continue
            scanner = pattern.get("scanner")
            confidence = pattern.get("confidence", 0) or 0
            if scanner:
                try:
                    confidence_value = float(confidence)
                except (TypeError, ValueError):
                    confidence_value = 0.0
                pattern_bonus[scanner] = max(pattern_bonus.get(scanner, 0.0), confidence_value)

        regime_metrics = analytics.get("regime_metrics", {}) if isinstance(analytics, dict) else {}
        feature_scores = analytics.get("feature_scores", {}) if isinstance(analytics, dict) else {}
        confidence_score = analytics.get("confidence", 0.5) if isinstance(analytics, dict) else 0.5

        scanner_weights = {
            scanner: min(1.0, max(0.0, float(score)))
            for scanner, score in scanner_metrics.items()
        }

        # Apply pattern bonuses to scanner weights
        for scanner, bonus in pattern_bonus.items():
            base = float(scanner_weights.get(scanner, 0.5))
            scanner_weights[scanner] = min(1.0, max(0.0, base + bonus * 0.1))

        regime_weights = {
            regime: min(1.0, max(0.0, float(score)))
            for regime, score in regime_metrics.items()
        }
        feature_weights = {
            feature: min(1.0, max(0.0, float(score)))
            for feature, score in feature_scores.items()
        }
        confidence_weight = min(1.0, max(0.0, float(confidence_score)))

        return {
            "scanner_weights": scanner_weights,
            "regime_weights": regime_weights,
            "feature_weights": feature_weights,
            "confidence_weight": confidence_weight,
        }
