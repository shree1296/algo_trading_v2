"""Confirmation engine — probability >= 72%, confidence >= 75% thresholds aligned with entry signal."""

from __future__ import annotations

from typing import Any


class ConfirmationEngine:
    """Confirm a candidate based on alignment between probability and supporting factors.

    Thresholds: probability >= 72%, confidence >= 75% to match EntrySignal gates.
    Requires at least 3 confirming checks to pass.
    """

    def __init__(self) -> None:
        self.probability_threshold = 72.0
        self.confidence_threshold = 75.0
        self.feature_threshold = 0.7
        self.scanner_threshold = 0.7
        self.pcr_threshold = 0.8
        self.oi_threshold = 0.2
        self.brain_score_threshold = 45.0

    def evaluate(self, payload: dict[str, Any]) -> dict[str, Any]:
        metadata = payload.get("metadata") or {}
        probability = float(payload.get("win_probability") or payload.get("probability") or 0.0)
        confidence = float(payload.get("confidence") or 0.0)
        feature_strength = float(metadata.get("feature_strength") or 0.0)
        scanner_strength = float(metadata.get("scanner_strength") or 0.0)
        pcr = float(metadata.get("pcr") or 0.0)
        oi_buildup = float(metadata.get("oi_buildup") or 0.0)

        checks = []
        if probability >= self.probability_threshold:
            checks.append("probability above threshold")
        if confidence >= self.confidence_threshold:
            checks.append("confidence above threshold")
        if feature_strength >= self.feature_threshold:
            checks.append("feature agreement")
        if scanner_strength >= self.scanner_threshold:
            checks.append("scanner agreement")
        if pcr >= self.pcr_threshold or oi_buildup >= self.oi_threshold:
            checks.append("option-chain confirmation")
        if feature_strength >= 0.8 and scanner_strength >= 0.8:
            checks.append("strong_feature_scanner_alignment")

        # Brain Score check
        brain_score = float(payload.get("brain_score") or metadata.get("brain_score") or 0.0)
        if brain_score >= self.brain_score_threshold:
            checks.append("brain_score_confirmation")
        if brain_score >= 70.0:
            checks.append("strong_brain_score_alignment")

        passed = len(checks) >= 3
        return {"passed": passed, "checks": checks}

