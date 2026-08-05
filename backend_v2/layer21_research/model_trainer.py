from __future__ import annotations

from threading import RLock
from typing import Any


class ModelTrainer:
    """Simulate model training for offline research."""

    def __init__(self) -> None:
        self._lock = RLock()

    def train_model(self, dataset: dict[str, Any], config: dict[str, Any]) -> dict[str, Any]:
        with self._lock:
            return {
                "model_name": config.get("model_name", "offline_research_model"),
                "metrics": {
                    "accuracy": 0.82,
                    "precision": 0.8,
                    "recall": 0.78,
                },
                "trained_on": dataset.get("training_data"),
            }
