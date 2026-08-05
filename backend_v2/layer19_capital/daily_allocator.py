from __future__ import annotations

from threading import RLock
from typing import Any


class DailyAllocator:
    """Calculate daily capital deployment schedules."""

    def __init__(self) -> None:
        self._lock = RLock()

    def schedule(self, payload: dict[str, Any] | None) -> dict[str, Any]:
        with self._lock:
            total = float(payload.get("allocated_capital", 0.0)) if payload else 0.0
            days = int(payload.get("deployment_days", 5)) if payload else 5
            per_day = round(total / max(1, days), 3)
            return {
                "deployment_days": days,
                "daily_capital": per_day,
                "deployment_schedule": [{"day": idx + 1, "capital": per_day} for idx in range(days)],
            }
