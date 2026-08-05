from __future__ import annotations

from typing import Any


class CandidateRanker:
    """Filter and rank scanner outputs using a weighted composite score.

    The composite score combines multiple signals:
      - probability (35%)
      - scanner score (25%)
      - confidence (15%)
      - brain score (15%)
      - pattern richness (10%)

    All scores are expected to be in the range 0–100. Missing fields are
    replaced with the scanner score (to avoid dropping candidates), and
    the composite is computed as a weighted sum.
    """

    def __init__(
        self,
        min_score: float = 50.0,
        max_candidates: int = 100,
        weight_probability: float = 0.35,
        weight_scanner: float = 0.25,
        weight_confidence: float = 0.15,
        weight_brain: float = 0.15,
        weight_pattern: float = 0.10,
    ) -> None:
        self.min_score = min_score
        self.max_candidates = max_candidates
        self.weights = {
            "probability": weight_probability,
            "scanner": weight_scanner,
            "confidence": weight_confidence,
            "brain": weight_brain,
            "pattern": weight_pattern,
        }

    def _safe_float(self, value: Any, default: float = 0.0) -> float:
        try:
            return float(value) if value is not None else default
        except (TypeError, ValueError):
            return default

    def _extract_score(self, candidate: dict[str, Any], field: str, default: float | None = None) -> float:
        """
        Extract a numeric field from candidate, checking both top-level and nested metadata.
        """
        # Try top-level first
        value = candidate.get(field)
        if value is not None:
            return self._safe_float(value)

        # Fallback to metadata
        metadata = candidate.get("metadata") or {}
        if isinstance(metadata, dict):
            value = metadata.get(field)
            if value is not None:
                return self._safe_float(value)

        # Use default if provided, else use scanner score as fallback
        if default is not None:
            return default
        # Fallback to scanner score (score field)
        return self._safe_float(candidate.get("score", 0.0))

    def _compute_pattern_score(self, candidate: dict[str, Any]) -> float:
        """Convert number of patterns to a 0–100 score."""
        patterns = candidate.get("patterns") or []
        if not isinstance(patterns, list):
            patterns = []
        # Cap at 5 patterns = 100%
        return min(100.0, len(patterns) * 20.0)

    def _compute_composite_score(self, candidate: dict[str, Any]) -> float:
        """
        Compute a weighted composite score from available signals.
        """
        # Extract signals
        scanner_score = self._safe_float(candidate.get("score", 0.0))
        probability = self._extract_score(candidate, "probability", default=scanner_score)
        confidence = self._extract_score(candidate, "confidence", default=scanner_score)
        brain_score = self._extract_score(candidate, "brain_score", default=scanner_score)
        pattern_score = self._compute_pattern_score(candidate)

        # Weighted sum
        composite = (
            self.weights["probability"] * probability
            + self.weights["scanner"] * scanner_score
            + self.weights["confidence"] * confidence
            + self.weights["brain"] * brain_score
            + self.weights["pattern"] * pattern_score
        )
        return round(composite, 2)

    def rank(self, candidates: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """
        Filter candidates by composite score, sort descending, and return top N.
        """
        if not candidates:
            return []

        # Compute composite score for each candidate
        for candidate in candidates:
            candidate["_composite_score"] = self._compute_composite_score(candidate)

        # Filter by min_score (composite)
        filtered = [
            candidate
            for candidate in candidates
            if candidate["_composite_score"] >= self.min_score
        ]

        # Sort by composite score descending
        filtered.sort(key=lambda item: item["_composite_score"], reverse=True)

        # Return top N, preserving the composite score as rank_score
        top = filtered[: self.max_candidates]
        for candidate in top:
            cs = candidate.pop("_composite_score", None)
            if cs is not None:
                candidate["rank_score"] = cs
        return top
