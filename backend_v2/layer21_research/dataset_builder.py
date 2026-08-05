from __future__ import annotations

from threading import RLock
from typing import Any


class DatasetBuilder:
    """Build offline research datasets from historical market events."""

    def __init__(self) -> None:
        self._lock = RLock()

    def build_dataset(self, payload: dict[str, Any]) -> dict[str, Any]:
        with self._lock:
            return {
                "training_data": payload.get("historical_data", []),
                "features": payload.get("features", []),
                "target": payload.get("target", "next_move"),
            }
