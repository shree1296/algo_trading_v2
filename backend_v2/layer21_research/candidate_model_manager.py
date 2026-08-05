from __future__ import annotations

from threading import RLock
from typing import Any


class CandidateModelManager:
    """Manage candidate model records for offline research."""

    def __init__(self) -> None:
        self._lock = RLock()
        self._candidates: list[dict[str, Any]] = []

    def store_candidate(self, model: dict[str, Any], payload: dict[str, Any]) -> dict[str, Any]:
        with self._lock:
            candidate = {
                "candidate_id": payload.get("experiment_id", "candidate-1"),
                "model_name": model.get("model_name"),
                "status": "stored",
                "model_metadata": model,
            }
            self._candidates.append(candidate)
            return candidate

    def get_candidates(self) -> list[dict[str, Any]]:
        with self._lock:
            return list(self._candidates)
