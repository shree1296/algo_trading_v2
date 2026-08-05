from __future__ import annotations

from threading import RLock
from typing import Any


class PatternRepository:
    """Repository for layer 13 library persistence. No business logic."""

    def __init__(self) -> None:
        self._lock = RLock()
        self._storage: dict[str, list[dict[str, Any]]] = {
            "PATTERN_LIBRARY": [],
            "PATTERN_HISTORY": [],
            "PATTERN_VERSIONS": [],
            "ARCHIVED_PATTERNS": [],
        }

    def save(self, namespace: str, payload: dict[str, Any]) -> dict[str, Any]:
        with self._lock:
            self._storage.setdefault(namespace, []).append(payload)
            return payload

    def list(self, namespace: str) -> list[dict[str, Any]]:
        with self._lock:
            return list(self._storage.get(namespace, []))
