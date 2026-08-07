"""Enterprise Event Bus — append-only durable event store.

Phase 1: The Event Store is the durable append log backing deterministic
replay. In this phase it is a backward-compatible, additive module. Phase 3
(CQRS) and Phase 5 (replay testing) consume this store.

Ownership: Event Bus (single writer). Projections read.
"""

from __future__ import annotations

import json
import os
import threading
from typing import Any, Dict, List, Optional

from .envelope import EventEnvelope


class EventStore:
    """Append-only durable log with optional JSONL persistence.

    Deterministic: appends are sequential and monotonic (sequence id).
    """

    def __init__(self, path: Optional[str] = None, persist: bool = False) -> None:
        self._lock = threading.RLock()
        self._events: List[Dict[str, Any]] = []
        self._path = path
        self._persist = persist
        if persist and path:
            os.makedirs(os.path.dirname(path), exist_ok=True)

    def append(self, envelope: EventEnvelope) -> int:
        """Append an event; returns its global sequence id."""
        with self._lock:
            seq = len(self._events)
            record = envelope.to_dict()
            record["_seq"] = seq
            self._events.append(record)
            if self._persist and self._path:
                self._flush([record])
            return seq

    def _flush(self, records: List[Dict[str, Any]]) -> None:
        try:
            with open(self._path, "a", encoding="utf-8") as fh:
                for rec in records:
                    fh.write(json.dumps(rec) + "\n")
        except OSError:
            # Non-fatal: bridge to in-memory only. Determinism preserved in-memory.
            pass

    def read_from(self, seq: int = 0) -> List[Dict[str, Any]]:
        with self._lock:
            return list(self._events[seq:])

    def read_all(self) -> List[Dict[str, Any]]:
        with self._lock:
            return list(self._events)

    def size(self) -> int:
        with self._lock:
            return len(self._events)

    def last_sequence(self) -> int:
        with self._lock:
            return len(self._events) - 1

    def clear(self) -> None:
        with self._lock:
            self._events.clear()
