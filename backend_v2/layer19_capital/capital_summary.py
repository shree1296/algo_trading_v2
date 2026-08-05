from __future__ import annotations

from threading import RLock
from typing import Any


class CapitalSummary:
    """Summarize capital optimization recommendations."""

    def __init__(self) -> None:
        self._lock = RLock()

    def summarize(self, payload: dict[str, Any] | None) -> dict[str, Any]:
        with self._lock:
            return {
                "target_deployable": payload.get("total_deployable_capital", 0.0),
                "optimal_position_size": payload.get("optimal_capital", 0.0),
                "capital_buffer": payload.get("safe_capital", 0.0),
                "scanner_budgets": payload.get("scanner_budgets", []),
                "summary_note": "Layer 19 capital optimization completed.",
            }
