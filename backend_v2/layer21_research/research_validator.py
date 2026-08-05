from __future__ import annotations

from threading import RLock
from typing import Any


class ResearchValidator:
    """Validate research payloads for offline research execution."""

    def __init__(self) -> None:
        self._lock = RLock()

    def validate(self, payload: dict[str, Any] | None) -> bool:
        with self._lock:
            if not payload or not isinstance(payload, dict):
                return False
            if "event_type" not in payload or "payload" not in payload:
                return False
            return True
