from __future__ import annotations

from threading import RLock
from typing import Any


class ResearchSummary:
    """Generate concise summaries of research experiment results."""

    def __init__(self) -> None:
        self._lock = RLock()

    def summarize(self, result: dict[str, Any] | None) -> dict[str, Any] | None:
        with self._lock:
            if not result or not isinstance(result, dict):
                return None
            return {
                "experiment_id": result.get("experiment_id"),
                "model_name": result.get("model_name"),
                "metrics": result.get("metrics"),
                "benchmark_score": result.get("benchmark_score"),
                "candidate_status": result.get("candidate_status"),
            }
