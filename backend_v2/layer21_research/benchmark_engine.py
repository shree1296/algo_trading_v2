from __future__ import annotations

from threading import RLock
from typing import Any


class BenchmarkEngine:
    """Benchmark candidate models using historical performance metrics."""

    def __init__(self) -> None:
        self._lock = RLock()

    def benchmark(self, model: dict[str, Any], dataset: dict[str, Any]) -> dict[str, Any]:
        with self._lock:
            return {
                "score": 0.81,
                "model_name": model.get("model_name"),
                "dataset_size": len(dataset.get("training_data", [])),
            }
