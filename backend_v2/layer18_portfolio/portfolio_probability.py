from __future__ import annotations

from threading import RLock
from typing import Any


class PortfolioProbability:
    """Compute portfolio-level probability metrics."""

    def __init__(self) -> None:
        self._lock = RLock()

    def calculate(self, payload: dict[str, Any] | None) -> dict[str, Any]:
        with self._lock:
            positions = payload.get("positions", []) if payload else []
            exposure = sum(float(position.get("exposure", 0)) for position in positions)
            directional_mix = sum(1 for position in positions if position.get("side") == "LONG") / max(1, len(positions))
            risk_score = min(1.0, max(0.0, 0.1 + len(positions) * 0.04 + abs(directional_mix - 0.5) * 0.2))
            expected_return = round(exposure / 1_000_000, 3)
            win_probability = round(max(0.05, min(0.95, 0.65 - risk_score * 0.15 + expected_return * 0.1)), 3)
            drawdown_probability = round(min(0.95, max(0.05, risk_score + 0.18)), 3)
            return {
                "portfolio_expected_return": expected_return,
                "portfolio_risk_score": round(risk_score, 3),
                "portfolio_win_probability": win_probability,
                "portfolio_drawdown_probability": drawdown_probability,
            }
