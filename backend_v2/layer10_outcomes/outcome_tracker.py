from __future__ import annotations

from typing import Any


class OutcomeTracker:
    """Record and maintain the lifecycle state for predictions and trades."""

    def __init__(self) -> None:
        self.history: list[dict[str, Any]] = []

    def record(self, payload: dict[str, Any]) -> dict[str, Any]:
        self.history.append(payload)
        return payload
