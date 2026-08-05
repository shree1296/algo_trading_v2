from __future__ import annotations

from threading import RLock
from typing import Any


class IndexRiskEngine:
    """Estimate market and index dependence for the portfolio."""

    def __init__(self) -> None:
        self._lock = RLock()

    def evaluate(self, payload: dict[str, Any] | None) -> dict[str, Any]:
        with self._lock:
            positions = payload.get("positions", []) if payload else []
            net_exposure = sum(float(position.get("exposure", 0)) for position in positions if position.get("side") == "LONG")
            net_exposure -= sum(float(position.get("exposure", 0)) for position in positions if position.get("side") == "SHORT")
            return {
                "nifty_beta": round(min(2.5, max(0.2, abs(net_exposure) / 1000000)), 3),
                "banknifty_beta": round(min(2.0, max(0.15, abs(net_exposure) / 1200000)), 3),
                "market_exposure": round(min(1.0, max(0.0, abs(net_exposure) / 500000)), 3),
                "index_dependence": round(min(1.0, max(0.1, abs(net_exposure) / 400000)), 3),
            }
