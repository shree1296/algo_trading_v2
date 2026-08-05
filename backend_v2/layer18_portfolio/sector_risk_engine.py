from __future__ import annotations

from threading import RLock
from typing import Any


class SectorRiskEngine:
    """Calculate sector concentration risk for the portfolio."""

    def __init__(self) -> None:
        self._lock = RLock()

    def evaluate(self, payload: dict[str, Any] | None) -> dict[str, Any]:
        with self._lock:
            positions = payload.get("positions", []) if payload else []
            sectors = {}
            for position in positions:
                sector = position.get("sector", "UNKNOWN")
                sectors[sector] = sectors.get(sector, 0) + 1
            total = max(1, len(positions))
            sector_concentration = {name: round(count / total, 3) for name, count in sectors.items()}
            return {"sector_concentration": sector_concentration, "dominant_sector": max(sector_concentration, key=sector_concentration.get) if sector_concentration else "NONE"}
