from __future__ import annotations

from typing import Any, Callable


class ScannerRegistry:
    """Register and resolve Layer 5 scanner implementations.

    Layer 5 performs evidence fusion ONLY. Every scanner consumes the
    authoritative Layer 4 evidence sub-scores (``*_score``) produced by
    ``FeatureEngine.compute_derived_scores`` and MUST NOT re-derive
    momentum, OI, greeks, volatility, market structure, PCR or regime
    from raw indicators.
    """

    @staticmethod
    def _ds(vector: dict[str, Any], *keys: str, default: float = 0.0) -> float:
        """Read a derived score from the nested 'derived_scores' dict (contract-canonical)."""
        scores = vector.get("derived_scores") if isinstance(vector.get("derived_scores"), dict) else {}
        for key in keys:
            val = scores.get(key, vector.get(key, default))
            if val is not None:
                try:
                    return float(val)
                except (TypeError, ValueError):
                    pass
        return default

    def __init__(self) -> None:
        self._scanners: dict[str, Callable[[dict[str, Any]], dict[str, Any]]] = {}
        self._initialized = False

    def register(self, name: str, scanner: Callable[[dict[str, Any]], dict[str, Any]]) -> None:
        self._scanners[name] = scanner

    def get(self, name: str) -> Callable[[dict[str, Any]], dict[str, Any]] | None:
        return self._scanners.get(name)

    def list_scanners(self) -> list[str]:
        return list(self._scanners.keys())

    def initialize(self) -> None:
        if self._initialized:
            return
        self.register("momentum_burst", self._momentum_burst)
        self.register("gamma_squeeze", self._gamma_squeeze)
        self.register("mean_reversion", self._mean_reversion)
        self.register("expiry_anomaly", self._expiry_anomaly)
        self.register("smart_positioning", self._smart_positioning)
        self.register("fair_value_gap", self._fair_value_gap)
        self._initialized = True

    def _momentum_burst(self, vector: dict[str, Any]) -> dict[str, Any]:
        # Authoritative Layer 4 sub-scores (evidence fusion only; never re-derive).
        momentum_score = self._ds(vector, "momentum_score")
        feature_strength = float(vector.get("feature_strength", 0.0) or 0.0)
        sentiment = float(vector.get("sentiment_score", 0.0) or 0.0)
        oi_score = self._ds(vector, "oi_score")
        score = min(100.0, (momentum_score * 60.0) + (feature_strength * 20.0) + (sentiment * 10.0) + (oi_score * 10.0))
        if score < 70.0:
            return {}
        return {
            "symbol": vector.get("symbol"),
            "score": round(score, 2),
            "reason": "Momentum burst detected",
            "metadata": {"scanner_name": "momentum_burst", "regime": vector.get("regime"), "feature_strength": feature_strength, "sentiment_score": sentiment, "momentum_score": momentum_score},
        }

    def _gamma_squeeze(self, vector: dict[str, Any]) -> dict[str, Any]:
        # Authoritative Layer 4 sub-scores (evidence fusion only).
        greeks_score = self._ds(vector, "greeks_score")
        momentum_score = self._ds(vector, "momentum_score")
        volatility_score = self._ds(vector, "volatility_score")
        spread = float(vector.get("spread_pct", 0.0) or 0.0)
        score = min(100.0, (greeks_score * 40.0) + (volatility_score * 30.0) + (momentum_score * 30.0))
        if score < 70.0 or spread > 2.0:
            return {}
        return {
            "symbol": vector.get("symbol"),
            "score": round(score, 2),
            "reason": "Gamma squeeze conditions",
            "metadata": {"scanner_name": "gamma_squeeze", "greeks_score": greeks_score, "spread_pct": spread},
        }

    def _mean_reversion(self, vector: dict[str, Any]) -> dict[str, Any]:
        # Authoritative Layer 4 sub-scores (evidence fusion only).
        market_structure_score = self._ds(vector, "market_structure_score")
        pcr_score = self._ds(vector, "pcr_score")
        feature_strength = float(vector.get("feature_strength", 0.0) or 0.0)
        score = min(100.0, (market_structure_score * 50.0) + (pcr_score * 30.0) + (feature_strength * 20.0))
        if score < 65.0:
            return {}
        return {
            "symbol": vector.get("symbol"),
            "score": round(score, 2),
            "reason": "Mean reversion bias near max pain",
            "metadata": {"scanner_name": "mean_reversion", "pcr_score": pcr_score, "market_structure_score": market_structure_score},
        }

    def _expiry_anomaly(self, vector: dict[str, Any]) -> dict[str, Any]:
        volatility_regime = str(vector.get("volatility_regime") or "NORMAL").upper()
        if volatility_regime != "HIGH":
            return {}
        volatility_score = self._ds(vector, "volatility_score")
        momentum_score = self._ds(vector, "momentum_score")
        score = 75.0 + min(15.0, (volatility_score * 10.0) + (momentum_score * 10.0))
        return {
            "symbol": vector.get("symbol"),
            "score": round(score, 2),
            "reason": "Expiry volatility anomaly",
            "metadata": {"scanner_name": "expiry_anomaly", "regime": volatility_regime, "volatility_score": volatility_score},
        }

    def _smart_positioning(self, vector: dict[str, Any]) -> dict[str, Any]:
        flow_bias = str(vector.get("flow_bias", "NEUTRAL")).upper()
        oi_score = self._ds(vector, "oi_score")
        pcr_score = self._ds(vector, "pcr_score")
        market_structure_score = self._ds(vector, "market_structure_score")
        feature_strength = float(vector.get("feature_strength", 0.0) or 0.0)
        score = 0.0
        if flow_bias in {"BULLISH", "BEARISH"}:
            score += 25.0
        score += oi_score * 20.0
        score += pcr_score * 15.0
        score += market_structure_score * 20.0
        score += feature_strength * 20.0
        if score >= 70.0:
            return {
                "symbol": vector.get("symbol"),
                "score": round(score, 2),
                "reason": "Institutional positioning signal",
                "metadata": {"scanner_name": "smart_positioning", "flow_bias": flow_bias, "pcr_score": pcr_score, "feature_strength": feature_strength},
            }
        return {}

    def _fair_value_gap(self, vector: dict[str, Any]) -> dict[str, Any]:
        config = vector.get("scanner_config") or {}
        min_gap_pct = float(config.get("fvg_min_gap_pct", 0.8) or 0.8)
        min_volume_accel = float(config.get("fvg_min_volume_accel", 1.5) or 1.5)
        min_oi_accel = float(config.get("fvg_min_oi_accel", 0.05) or 0.05)
        min_feature_strength = float(config.get("fvg_min_feature_strength", 0.5) or 0.5)
        min_score = float(config.get("fvg_min_score", 70.0) or 70.0)

        gap_pct = float(vector.get("fvg_gap_pct", 0.0) or 0.0)
        direction = str(vector.get("fvg_direction") or "").lower()
        timeframe = str(vector.get("fvg_timeframe") or "15m")
        volume_accel = float(vector.get("volume_acceleration", 0.0) or 0.0)
        oi_accel = float(vector.get("oi_acceleration", 0.0) or 0.0)
        feature_strength = float(vector.get("feature_strength", 0.0) or 0.0)

        if gap_pct < min_gap_pct:
            return {}
        if volume_accel < min_volume_accel:
            return {}
        if oi_accel < min_oi_accel:
            return {}
        if feature_strength < min_feature_strength:
            return {}
        if direction not in {"bullish", "bearish"}:
            return {}

        score = min(100.0, 55.0 + (gap_pct * 8.0) + (volume_accel * 4.0) + (oi_accel * 20.0) + (feature_strength * 12.0))
        if score < min_score:
            return {}

        return {
            "symbol": vector.get("symbol"),
            "score": round(score, 2),
            "reason": f"Fair value gap {direction} detected on {timeframe}",
            "metadata": {
                "scanner_name": "fair_value_gap",
                "direction": direction,
                "timeframe": timeframe,
                "gap_pct": gap_pct,
                "volume_acceleration": volume_accel,
                "oi_acceleration": oi_accel,
                "feature_strength": feature_strength,
            },
        }
