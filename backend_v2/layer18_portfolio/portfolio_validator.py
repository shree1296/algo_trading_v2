from __future__ import annotations

from threading import RLock
from typing import Any


class PortfolioValidator:
    """Validate portfolio analysis output and guard against malformed payloads."""

    def __init__(self) -> None:
        self._lock = RLock()

    def validate(self, payload: dict[str, Any] | None) -> bool:
        with self._lock:
            if not payload:
                return False
            positions = payload.get("positions") or []
            return isinstance(positions, list) and len(positions) > 0
