from __future__ import annotations

from typing import Any

from .probability_registry import ProbabilityRegistry


class ScoringEngine:
    """Scoring engine that computes baseline probability from scanner score and features.

    Incorporates:
        - Scanner score (from Layer 5)
        - Feature-weighted probability (from Layer 4 indicators)
        - Model ensemble (registered scoring models)
    """

    # ── Feature weights ──────────────────────────────────────────────
    FEATURE_WEIGHTS = {
        "scanner": 0.20,
        "feature_strength": 0.20,
        "sentiment": 0.15,
        "momentum": 0.15,
        "oi": 0.10,
        "market_structure": 0.10,
        "greeks": 0.05,
        "liquidity": 0.05,
    }

    def __init__(self, registry: ProbabilityRegistry, confidence_engine: Any) -> None:
        self.registry = registry
        self.confidence_engine = confidence_engine
        self._initialized = False

    def initialize(self) -> None:
        """Ensure registry is ready."""
        if not self._initialized:
            self.registry.initialize()
            self._initialized = True

    @staticmethod
    def _clip(value: float) -> float:
        return max(0.0, min(1.0, float(value)))

# ── Feature score extraction ────────────────────────────────────
    def _extract_feature_scores(self, payload: dict[str, Any]) -> dict[str, float]:
        """Extract feature scores for evidence fusion.

        Layer 6 performs evidence fusion ONLY. It consumes the authoritative
        Layer 4 sub-scores (momentum_score, oi_score, greeks_score,
        market_structure_score, liquidity_score) and never re-derives them.
        Fallbacks preserve backward compatibility with pre-Phase-2 vectors.
        """
        features = payload.get("features") or {}
        return {
            "feature_strength": self._clip(features.get("feature_strength", 0.5)),
            "sentiment": self._clip(features.get("sentiment_score", 0.5)),
            # Authoritative Layer 4 sub-scores (evidence fusion inputs).
            "momentum": self._clip(features.get("momentum_score", 0.5)),
            "oi": self._clip(features.get("oi_score", 0.5)),
            "market_structure": self._clip(features.get("market_structure_score", 0.5)),
            "greeks": self._clip(features.get("greeks_score", 0.5)),
            "liquidity": self._clip(features.get("liquidity_score", 0.5)),
        }

    def _feature_probability(self, payload: dict[str, Any]) -> float:
        scores = self._extract_feature_scores(payload)
        prob = 0.0
        prob += scores["feature_strength"] * self.FEATURE_WEIGHTS["feature_strength"]
        prob += scores["sentiment"] * self.FEATURE_WEIGHTS["sentiment"]
        prob += scores["momentum"] * self.FEATURE_WEIGHTS["momentum"]
        prob += scores["oi"] * self.FEATURE_WEIGHTS["oi"]
        prob += scores["market_structure"] * self.FEATURE_WEIGHTS["market_structure"]
        prob += scores["greeks"] * self.FEATURE_WEIGHTS["greeks"]
        prob += scores["liquidity"] * self.FEATURE_WEIGHTS["liquidity"]
        return prob

    def score(self, payload: dict[str, Any]) -> dict[str, Any]:
        """Compute baseline probability from scanner + features + ensemble."""
        self.initialize()

        # ── Warm‑up guard with default "READY" ──────────────────────
        feature_metadata = payload.get("feature_metadata", {})
        feature_state = feature_metadata.get("feature_state", "READY")
        if feature_state != "READY":
            return {
                "probability": 0.0,
                "confidence": 0.0,
                "models": [],
                "status": "WARMING_UP",
                "feature_probability": 0.0,
                "scanner_probability": 0.0,
                "model_probability": 0.0,
                "feature_completeness": None,
            }

        # ── Feature‑based probability with completeness weighting ──
        feature_probability = self._feature_probability(payload)
        completeness = self._clip(
            payload.get("features", {}).get("completeness_score", 100.0) / 100.0
        )
        feature_probability *= completeness

        # ── Ensemble models ──────────────────────────────────────────
        models = []
        for model_name in ("weighted_score", "confidence_weighted"):
            model = self.registry.get(model_name)
            if model:
                models.append(model(payload))

        if models:
            # Normalize model probabilities (if >1, assume percent)
            normalized_probs = []
            for m in models:
                prob = m.get("probability", 0.0)
                if prob > 1.0:
                    prob /= 100.0
                normalized_probs.append(prob)
            model_probability = sum(normalized_probs) / len(models)
        else:
            model_probability = 0.0

        # ── Scanner score ────────────────────────────────────────────
        scanner_score = float(payload.get("scanner_score", payload.get("score", 0.0)))
        scanner_probability = self._clip(scanner_score / 100.0)

        # ── Final blend ──────────────────────────────────────────────
        final_probability = (
            scanner_probability * self.FEATURE_WEIGHTS["scanner"]
            + model_probability * 0.40
            + feature_probability * 0.40
        )
        final_probability = max(0.0, min(1.0, final_probability))

        # ── Confidence ──────────────────────────────────────────────
        confidence = self.confidence_engine.compute_confidence(payload, final_probability * 100.0)

        return {
            "probability": round(final_probability * 100.0, 2),
            "confidence": round(confidence, 2),
            "models": [m.get("model") for m in models],
            "feature_probability": round(feature_probability * 100.0, 2),
            "scanner_probability": round(scanner_probability * 100.0, 2),
            "model_probability": round(model_probability * 100.0, 2),
            "feature_completeness": payload.get("features", {}).get("completeness_score"),
        }