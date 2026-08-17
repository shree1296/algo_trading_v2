from __future__ import annotations

from typing import Any, Callable

from .probability_specialists import (
    BaselineProbability,
    MomentumProbability,
    ReversionProbability,
    VolatilityProbability,
)


class ProbabilityRegistry:
    """Register probability scoring strategies and specialist models for Layer 6.

    Acts as the single source of truth — both the ensemble models used by
    ScoringEngine and the pattern-specific specialists used by ProbabilityEngine
    are registered here rather than living in separate hardcoded lookups.
    """

    def __init__(self) -> None:
        self._models: dict[str, Callable[[dict[str, Any]], dict[str, Any]]] = {}
        self._specialists: dict[str, Callable] = {}
        self._initialized = False

    def register(self, name: str, model: Callable[[dict[str, Any]], dict[str, Any]]) -> None:
        """Register an ensemble model (weighted_score, confidence_weighted, etc.)."""
        self._models[name] = model

    def get(self, name: str) -> Callable[[dict[str, Any]], dict[str, Any]] | None:
        """Retrieve an ensemble model by name."""
        return self._models.get(name)

    def register_specialist(self, pattern_type: str, specialist: Callable) -> None:
        """Register a specialist probability model for a given pattern type."""
        self._specialists[pattern_type] = specialist

    def get_specialist(self, pattern_type: str) -> Callable:
        """Look up a specialist by pattern type; falls back to BaselineProbability."""
        specialist = self._specialists.get(pattern_type)
        if specialist is not None:
            return specialist
        return BaselineProbability()

    def get_count(self) -> int:
        """Return the number of registered specialists (used by validators).

        Ensures the registry exposes a consistent API for counting registered
        specialist models. Returns the count of pattern-type specialists.
        """
        return len(self._specialists)

    def initialize(self) -> None:
        """Register default models and specialists."""
        if self._initialized:
            return
        # Register ensemble models used by ScoringEngine
        self.register("weighted_score", self._weighted_score)
        self.register("confidence_weighted", self._confidence_weighted)

        # Register specialist models used by ProbabilityEngine
        # This ensures the registry is the single source of truth
        # instead of a parallel hardcoded dict inside get_specialist_model()
        self.register_specialist("momentum", MomentumProbability())
        self.register_specialist("reversion", ReversionProbability())
        self.register_specialist("volatility", VolatilityProbability())

        self._initialized = True

    def _weighted_score(self, payload: dict[str, Any]) -> dict[str, Any]:
        score = float(payload.get("score", 0.0) or 0.0)
        metadata = payload.get("metadata") or {}
        feature_strength = float(metadata.get("feature_strength", 0.0) or 0.0)
        sentiment_score = float(metadata.get("sentiment_score", 0.0) or 0.0)
        pcr = float(metadata.get("pcr", 1.0) or 1.0)
        regime = str(metadata.get("regime") or "RANGE_BOUND").upper()
        pcr_term = max(0.0, 1.0 - abs(pcr - 1.0))
        regime_bonus = 0.08 if "MOMENTUM_BULL" in regime else -0.05 if "MOMENTUM_BEAR" in regime else 0.0
        probability = min(100.0, max(0.0, (score * 0.6) + (feature_strength * 25.0) + (sentiment_score * 10.0) + (pcr_term * 8.0) + (regime_bonus * 100.0)))
        return {"probability": round(probability, 2), "model": "weighted_score"}

    def _confidence_weighted(self, payload: dict[str, Any]) -> dict[str, Any]:
        score = float(payload.get("score", 0.0) or 0.0)
        metadata = payload.get("metadata") or {}
        feature_strength = float(metadata.get("feature_strength", 0.0) or 0.0)
        confidence = float(metadata.get("confidence", 0.0) or 0.0)
        pcr = float(metadata.get("pcr", 1.0) or 1.0)
        pcr_term = max(0.0, 1.0 - abs(pcr - 1.0))
        probability = min(100.0, max(0.0, (score * 0.55) + (feature_strength * 20.0) + (confidence * 0.25) + (pcr_term * 10.0)))
        return {"probability": round(probability, 2), "model": "confidence_weighted"}
