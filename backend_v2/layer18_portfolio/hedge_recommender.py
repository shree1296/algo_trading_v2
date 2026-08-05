from __future__ import annotations

from threading import RLock
from typing import Any


class HedgeRecommender:
    """Suggest portfolio-level hedge actions based on risk posture."""

    def __init__(self) -> None:
        self._lock = RLock()

    def recommend(self, payload: dict[str, Any] | None) -> dict[str, Any]:
        with self._lock:
            positions = payload.get("positions", []) if payload else []
            if not positions:
                return {"suggested_hedge": "No hedge needed", "index_future": False, "options_hedge": False, "sector_hedge": False, "no_hedge": True}
            dominant = max(((position.get("sector", "UNKNOWN"), position.get("exposure", 0)) for position in positions), key=lambda item: item[1], default=("UNKNOWN", 0))[0]
            return {
                "suggested_hedge": f"Reduce {dominant} concentration with index futures",
                "index_future": True,
                "options_hedge": True,
                "sector_hedge": dominant != "UNKNOWN",
                "no_hedge": False,
            }
