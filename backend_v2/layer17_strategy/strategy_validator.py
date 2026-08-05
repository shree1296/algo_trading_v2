from __future__ import annotations

from typing import Any


class StrategyValidator:
    """Validate candidate strategy selection output before publication."""

    def validate(self, strategies: list[dict[str, Any]], weights: dict[str, float], minimum_confidence: float = 0.05) -> bool:
        if not strategies:
            return False

        names = [item["name"] for item in strategies if isinstance(item, dict) and item.get("name")]
        if len(names) != len(set(names)):
            return False

        total_weight = sum(weights.values())
        if round(total_weight, 4) != 1.0:
            return False

        for item in strategies:
            if not item.get("name"):
                return False
            if item.get("score", 0.0) < minimum_confidence:
                return False

        return True
