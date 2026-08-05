from __future__ import annotations

from datetime import datetime
from typing import Any


class AdaptiveLearning:
    """Consume analytics and pattern updates while updating the learning dataset."""

    def __init__(
        self,
        repository: Any,
        version_manager: Any,
        weight_optimizer: Any,
        threshold_optimizer: Any,
    ) -> None:
        self.repository = repository
        self.version_manager = version_manager
        self.weight_optimizer = weight_optimizer
        self.threshold_optimizer = threshold_optimizer
        self.analytics: dict[str, Any] = {}
        self.patterns: list[dict[str, Any]] = []

    def consume_analytics(self, analytics: dict[str, Any]) -> None:
        # Merge instead of wiping previous analytics so incremental updates don't erase prior signals.
        merged = dict(self.analytics) if isinstance(self.analytics, dict) else {}
        merged.update(analytics or {})
        self.analytics = merged


    def consume_patterns(self, patterns: list[dict[str, Any]]) -> None:
        self.patterns = patterns or []

    def update_learning_dataset(self) -> dict[str, Any]:
        payload = {
            "timestamp": datetime.utcnow().isoformat(),
            "analytics": self.analytics,
            "patterns": self.patterns,
        }
        self.repository.save("AI_LEARNING_STATE", payload)
        return payload

    def coordinate_optimizers(self) -> dict[str, Any]:
        weight_updates = self.weight_optimizer.optimize(self.analytics, self.patterns)
        threshold_updates = self.threshold_optimizer.recommend(self.analytics, self.patterns)
        model_metadata = {
            "timestamp": datetime.utcnow().isoformat(),
            "analytics": self.analytics,
            "patterns": self.patterns,
            "weight_updates": weight_updates,
            "threshold_updates": threshold_updates,
        }

        version = self.version_manager.create_version({
            # ModelVersionManager already stores metadata/status; keep only what it needs.
            "timestamp": model_metadata["timestamp"],
            "analytics": self.analytics,
            "patterns": self.patterns,
            "weight_updates": weight_updates,
            "threshold_updates": threshold_updates,
        })

        # Avoid duplicating near-identical metadata across multiple namespaces.
        # - AI_MODEL_VERSION: authoritative version + status record
        # - AI_WEIGHT_HISTORY: weights only
        # - AI_THRESHOLD_HISTORY: thresholds only
        # - AI_MODEL_HISTORY: full model promotion/rollback timeline records
        self.repository.save(
            "AI_MODEL_VERSION",
            {"version": version},
        )
        self.repository.save("AI_WEIGHT_HISTORY", {"version": version, "weights": weight_updates})
        self.repository.save("AI_THRESHOLD_HISTORY", {"version": version, "thresholds": threshold_updates})
        self.repository.save("AI_MODEL_HISTORY", {"version": version, "model": model_metadata})

        return {"version": version, "model_metadata": model_metadata}

