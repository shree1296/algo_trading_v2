from __future__ import annotations

from typing import Any


class SlippageEngine:
    """Calculate execution slippage and price impact."""

    def __init__(self) -> None:
        self.spread_factor = 0.25

    def calculate(self, order: dict[str, Any], expected_price: float, actual_price: float, spread: float | None = None) -> dict[str, Any]:
        spread_value = float(spread or 0.0)
        expected = float(expected_price or 0.0)
        actual = float(actual_price or 0.0)
        slippage = ((actual - expected) / expected * 100.0) if expected else 0.0
        return {
            "expected_price": expected,
            "actual_price": actual,
            "slippage_pct": round(slippage, 2),
            "spread": round(spread_value + self.spread_factor, 2),
            "order": order,
        }
