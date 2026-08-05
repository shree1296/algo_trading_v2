from __future__ import annotations

from threading import RLock
from typing import Any


class CorrelationEngine:
    """Evaluate concentration and correlation patterns across the portfolio."""

    def __init__(self) -> None:
        self._lock = RLock()

    def evaluate(self, payload: dict[str, Any] | None) -> dict[str, Any]:
        with self._lock:
            positions = payload.get("positions", []) if payload else []
            if not positions:
                return {"correlation": 0.0, "highly_correlated": [], "concentration_risk": 0.0}
            sectors = [position.get("sector", "UNK") for position in positions]
            sector_count = len(set(sectors))
            concentration = max(0.0, 1.0 - (sector_count / max(1, len(positions))))
            correlation = 0.35 + min(0.25, concentration)
            correlated = [
                {"symbols": [positions[0].get("symbol", "UNKNOWN"), positions[-1].get("symbol", "UNKNOWN")], "score": round(correlation, 3)}
            ] if len(positions) > 1 else []
            return {"correlation": round(correlation, 3), "highly_correlated": correlated, "concentration_risk": round(concentration, 3)}
