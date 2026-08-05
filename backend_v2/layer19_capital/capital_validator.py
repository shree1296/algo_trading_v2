from __future__ import annotations

from threading import RLock
from typing import Any


class CapitalValidator:
    """Validate payloads for the capital optimization layer."""

    def __init__(self) -> None:
        self._lock = RLock()

    def validate(self, payload: dict[str, Any] | None) -> bool:
        with self._lock:
            if not payload or not isinstance(payload, dict):
                return False
            return bool(payload)
