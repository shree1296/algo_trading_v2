from __future__ import annotations

from threading import RLock
from typing import Any


class PortfolioSummary:
    """Create a human-readable summary for portfolio health and recommended actions."""

    def __init__(self) -> None:
        self._lock = RLock()

    def summarize(self, payload: dict[str, Any] | None) -> dict[str, Any]:
        with self._lock:
            positions = payload.get("positions", []) if payload else []
            diversification = max(0.1, 1.0 - (len(positions) / 10.0))
            risk = payload.get("probability", {}).get("portfolio_risk_score", 0.0) if payload else 0.0
            return {
                "overall_portfolio_health": "HEALTHY" if risk < 0.6 else "RISKY",
                "diversification_score": round(diversification, 3),
                "risk_score": round(risk, 3),
                "expected_return": payload.get("probability", {}).get("portfolio_expected_return", 0.0) if payload else 0.0,
                "recommended_actions": ["Monitor concentrated sectors", "Review hedge posture"],
            }
