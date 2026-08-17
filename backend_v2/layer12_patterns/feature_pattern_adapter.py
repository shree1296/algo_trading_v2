"""
P3-2 Feature Pattern Compatibility Adapter.

This adapter preserves the exact behavior of the previously validated
Layer 4 FeatureEngine pattern heuristic while providing a dedicated
architectural boundary for future Layer 12/13 integration.

IMPORTANT:
- Behavior intentionally mirrors FeatureEngine._detect_patterns().
- No thresholds are changed.
- No pattern names are changed.
- No confidence calculations are changed.
- No behavior is intentionally added.
- Future migration to PatternDiscovery/PatternLibrary must preserve
  this compatibility contract.
"""

from __future__ import annotations

from typing import Any


class FeaturePatternAdapter:

    @staticmethod
    def _safe_float(value: Any, default: float = 0.0) -> float:
            if value is None:
                return default
            try:
                return float(value)
            except (TypeError, ValueError):
                return default

    @staticmethod
    def detect(vector: dict[str, Any], market_data: dict[str, Any]) -> list[dict[str, Any]]:
            patterns = []

            momentum = abs(FeaturePatternAdapter._safe_float(vector.get("price_acceleration"), 0.0))
            if momentum > 80.0:
                patterns.append({
                    "pattern": "Strong Momentum",
                    "confidence": min(1.0, momentum / 200.0),
                    "behavior": "breakout_tendency"
                })
            elif momentum > 40.0:
                patterns.append({
                    "pattern": "Moderate Momentum",
                    "confidence": 0.7,
                    "behavior": "trending"
                })

            max_pain_distance = FeaturePatternAdapter._safe_float(vector.get("max_pain_distance_pct"), 0.0)
            if max_pain_distance < 0.05:
                patterns.append({
                    "pattern": "Magnet Near Spot",
                    "confidence": 1.0 - max_pain_distance,
                    "behavior": "mean_reversion"
                })
            elif max_pain_distance < 0.15:
                patterns.append({
                    "pattern": "Max Pain Clustering",
                    "confidence": 0.8,
                    "behavior": "consolidation"
                })

            volatility_pct = FeaturePatternAdapter._safe_float(vector.get("volatility_pct"), 0.0)
            if volatility_pct > 40.0:
                patterns.append({
                    "pattern": "Volatility Expansion",
                    "confidence": min(1.0, volatility_pct / 100.0),
                    "behavior": "option_premium_play"
                })

            long_oi = FeaturePatternAdapter._safe_float(vector.get("long_oi_pct"), 0.0)
            short_oi = FeaturePatternAdapter._safe_float(vector.get("short_oi_pct"), 0.0)
            flow_imbalance = abs(long_oi - short_oi)
            if flow_imbalance > 0.15:
                direction = "Bullish" if long_oi > short_oi else "Bearish"
                patterns.append({
                    "pattern": f"{direction} Flow Imbalance",
                    "confidence": min(1.0, flow_imbalance / 0.5),
                    "behavior": "directional"
                })

            if volatility_pct < 20.0 and max_pain_distance < 0.1:
                patterns.append({
                    "pattern": "Volatility Squeeze",
                    "confidence": 0.9,
                    "behavior": "breakout_imminent"
                })

            gamma_exposure = FeaturePatternAdapter._safe_float(vector.get("gamma_exposure_pct"), 0.0)
            if gamma_exposure > 0.6:
                patterns.append({
                    "pattern": "Gamma Wall",
                    "confidence": 0.9,
                    "behavior": "pinning"
                })

            def _flow_norm(entry):
                return FeaturePatternAdapter._safe_float((entry or {}).get("normalized"))

            long_bu = _flow_norm(vector.get("long_buildup_entry"))
            short_bu = _flow_norm(vector.get("short_buildup_entry"))
            long_unw = _flow_norm(vector.get("long_unwinding_entry"))
            short_cov = _flow_norm(vector.get("short_covering_entry"))

            if long_bu > 0.25:
                klass = (vector.get("long_buildup_entry") or {}).get("classification", "WEAK")
                patterns.append({
                    "pattern": f"{klass.title()} Long Buildup",
                    "confidence": long_bu,
                    "behavior": "bullish_conviction"
                })
            if short_bu > 0.25:
                klass = (vector.get("short_buildup_entry") or {}).get("classification", "WEAK")
                patterns.append({
                    "pattern": f"{klass.title()} Short Buildup",
                    "confidence": short_bu,
                    "behavior": "bearish_conviction"
                })
            if long_unw > 0.25:
                klass = (vector.get("long_unwinding_entry") or {}).get("classification", "WEAK")
                patterns.append({
                    "pattern": f"{klass.title()} Long Unwinding",
                    "confidence": long_unw,
                    "behavior": "bullish_exit"
                })
            if short_cov > 0.25:
                klass = (vector.get("short_covering_entry") or {}).get("classification", "WEAK")
                patterns.append({
                    "pattern": f"{klass.title()} Short Covering",
                    "confidence": short_cov,
                    "behavior": "bearish_exit"
                })

            oi_change_pct = FeaturePatternAdapter._safe_float(vector.get("oi_change_pct"), 0.0)
            if oi_change_pct > 20.0:
                patterns.append({
                    "pattern": "OI Explosion",
                    "confidence": min(1.0, oi_change_pct / 50.0),
                    "behavior": "volatility_influx"
                })
            elif oi_change_pct < -20.0:
                patterns.append({
                    "pattern": "OI Collapse",
                    "confidence": min(1.0, abs(oi_change_pct) / 50.0),
                    "behavior": "liquidity_drain"
                })

            return patterns[:5]
