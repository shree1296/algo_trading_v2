from __future__ import annotations

from threading import RLock
from typing import Any


class HyperparameterSearch:
    """Simulate offline hyperparameter exploration."""

    def __init__(self) -> None:
        self._lock = RLock()

    def search(self, payload: dict[str, Any]) -> dict[str, Any]:
        with self._lock:
            return {
                "search_id": payload.get("experiment_id", "hp-search-1"),
                "parameters": {
                    "learning_rate": 0.001,
                    "batch_size": 32,
                    "dropout": 0.1,
                },
                "status": "completed",
            }
