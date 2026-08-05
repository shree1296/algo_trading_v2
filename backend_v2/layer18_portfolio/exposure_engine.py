from __future__ import annotations

from threading import RLock
from typing import Any


class ExposureEngine:
    """Compute net and risk-adjusted exposure metrics for the portfolio."""

    def __init__(self) -> None:
        self._lock = RLock()

    def evaluate(self, payload: dict[str, Any] | None) -> dict[str, Any]:
        with self._lock:
            positions = payload.get("positions", []) if payload else []
            long_exposure = sum(float(position.get("exposure", 0)) for position in positions if position.get("side") == "LONG")
            short_exposure = sum(float(position.get("exposure", 0)) for position in positions if position.get("side") == "SHORT")
            net_exposure = long_exposure - short_exposure
            delta_exposure = sum(float(position.get("delta", 0)) for position in positions)
            gamma_exposure = sum(float(position.get("gamma", 0)) for position in positions)
            theta_exposure = sum(float(position.get("theta", 0)) for position in positions)
            vega_exposure = sum(float(position.get("vega", 0)) for position in positions)
            directional_bias = 1.0 if net_exposure > 0 else -1.0 if net_exposure < 0 else 0.0
            concentration = min(1.0, max(0.0, (len(positions) / 10.0)))
            return {
                "net_exposure": round(net_exposure, 3),
                "long_exposure": round(long_exposure, 3),
                "short_exposure": round(short_exposure, 3),
                "delta_exposure": round(delta_exposure, 3),
                "gamma_exposure": round(gamma_exposure, 3),
                "theta_exposure": round(theta_exposure, 3),
                "vega_exposure": round(vega_exposure, 3),
                "directional_bias": round(directional_bias, 3),
                "concentration_score": round(concentration, 3),
            }
