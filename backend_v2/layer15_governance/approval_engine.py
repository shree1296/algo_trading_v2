from __future__ import annotations

from typing import Any


class ApprovalEngine:
    """Validate analytics thresholds before approving a model."""

    def __init__(
        self,
        min_accuracy: float = 0.7,
        min_confidence: float = 0.6,
    ) -> None:
        self.min_accuracy = min_accuracy
        self.min_confidence = min_confidence

    def is_approvable(self, payload: dict[str, Any]) -> bool:
        if not isinstance(payload, dict):
            return False

        analytics = payload.get("dataset_payload", {}).get("analytics", {})
        if not isinstance(analytics, dict):
            return False

        accuracy = float(analytics.get("accuracy", 0.0))
        confidence = float(analytics.get("confidence", 0.0))

        return accuracy >= self.min_accuracy and confidence >= self.min_confidence
