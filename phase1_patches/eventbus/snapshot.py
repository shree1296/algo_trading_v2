"""Enterprise Event Bus — snapshot store policy.

Owns snapshot persistence to bound replay cost. Phase 1 provides an
in-memory snapshot registry; Phase 3 (CQRS) replaces the backing with the
Projection Snapshot Store.

Ownership: Event Bus (snapshot policy). Projections read.
"""

from __future__ import annotations

import threading
from typing import Any, Dict, Optional


class SnapshotStore:
    """In-memory snapshot registry keyed by projection/aggregate."""

    def __init__(self) -> None:
        self._lock = threading.RLock()
        self._snapshots: Dict[str, Dict[str, Any]] = {}

    def put(self, key: str, snapshot: Dict[str, Any]) -> None:
        with self._lock:
            snapshot = dict(snapshot)
            snapshot["_seq"] = snapshot.get("_seq", 0)
            self._snapshots[key] = snapshot

    def get(self, key: str) -> Optional[Dict[str, Any]]:
        with self._lock:
            snap = self._snapshots.get(key)
            return dict(snap) if snap else None

    def keys(self) -> list[str]:
        with self._lock:
            return list(self._snapshots.keys())

    def clear(self) -> None:
        with self._lock:
            self._snapshots.clear()
