from __future__ import annotations

from threading import RLock
from typing import Any


class KellyOptimizer:
    """Recommend Kelly position sizing for portfolio capital."""

    def __init__(self) -> None:
        self._lock = RLock()

    def optimize(self, payload: dict[str, Any] | None) -> dict[str, Any]:
        with self._lock:
            win_prob = float(payload.get("portfolio_win_probability", 0.55))
            win_loss_ratio = float(payload.get("win_loss_ratio", 1.5))
            if win_loss_ratio <= 0:
                return {"kelly_fraction": 0.0, "optimal_capital": 0.0, "max_capital": 0.0, "safe_capital": 0.0}
            fraction = max(0.0, min(1.0, (win_prob - (1 - win_prob) / win_loss_ratio)))
            total_capital = float(payload.get("total_capital", 1000000))
            optimal = fraction * total_capital
            max_capital = min(total_capital, optimal * 1.2)
            safe_capital = min(total_capital, optimal * 0.8)
            return {
                "kelly_fraction": round(fraction, 3),
                "optimal_capital": round(optimal, 3),
                "max_capital": round(max_capital, 3),
                "safe_capital": round(safe_capital, 3),
            }
