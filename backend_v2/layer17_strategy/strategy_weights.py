from __future__ import annotations

from typing import Any


class StrategyWeights:
    """Assign dynamic strategy weights to the active strategy list."""

    def calculate(self, strategies: list[dict[str, Any]]) -> dict[str, float]:
        if not strategies:
            return {}

        total = sum(max(item.get("score", 0.0), 0.0) for item in strategies)
        if total <= 0:
            return {item["name"]: 0.0 for item in strategies}

        weights = {
            item["name"]: round(max(item.get("score", 0.0), 0.0) / total, 4)
            for item in strategies
        }
        return weights
