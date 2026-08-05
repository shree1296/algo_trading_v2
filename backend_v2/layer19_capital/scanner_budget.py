from __future__ import annotations

from threading import RLock
from typing import Any


class ScannerBudget:
    """Assign capital budgets across scanners."""

    def __init__(self) -> None:
        self._lock = RLock()

    def allocate(self, payload: dict[str, Any] | None) -> dict[str, Any]:
        with self._lock:
            budgets = payload.get("scanner_targets", ["Momentum", "OI", "Gamma", "Breakout", "Mean Reversion", "Custom"])
            total_budget = float(payload.get("allocated_capital", 1000000))
            per_scanner = round(total_budget / max(1, len(budgets)), 3)
            return {
                "scanner_budgets": [{"scanner": scanner, "capital_budget": per_scanner, "utilization": 0.0, "remaining_budget": per_scanner} for scanner in budgets]
            }
