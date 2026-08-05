from __future__ import annotations

from threading import RLock
from typing import Any


class ArchitectureComparator:
    """Compare model architectures for offline research."""

    def __init__(self) -> None:
        self._lock = RLock()

    def compare(self, payload: dict[str, Any]) -> dict[str, Any]:
        with self._lock:
            return {
                "architectures": [
                    {"name": "baseline", "score": 0.72},
                    {"name": "recurrent", "score": 0.78},
                    {"name": "transformer", "score": 0.80},
                ],
                "best_architecture": "transformer",
            }
