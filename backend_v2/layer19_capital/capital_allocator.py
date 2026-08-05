from __future__ import annotations

from threading import RLock
from typing import Any


class CapitalAllocator:
    """Allocate deployable capital across portfolio opportunities."""

    def __init__(self) -> None:
        self._lock = RLock()

    def allocate(self, payload: dict[str, Any] | None) -> dict[str, Any]:
        with self._lock:
            # Positions are currently unused here, but keep for future sizing logic.
            positions = payload.get("positions", []) if payload else []

            # Preferred contract fields (Layer19 should receive live Zerodha-derived values).
            # If missing, do not fabricate arbitrary defaults—treat as 0 and let validation handle it.
            total_available = payload.get("total_capital")
            reserved = payload.get("reserved_capital")

            total_available = float(total_available) if total_available is not None else 0.0
            reserved = float(reserved) if reserved is not None else 0.0

            deployable = max(0.0, total_available - reserved)

            allocated = deployable * 0.85
            return {
                "total_deployable_capital": round(deployable, 3),
                "capital_available": round(max(0.0, deployable - allocated), 3),
                "reserved_capital": round(reserved, 3),
                "allocated_capital": round(allocated, 3),
            }
