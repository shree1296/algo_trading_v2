"""Enterprise Event Bus — idempotency store.

Owns dedupe keys per consumer so that at-least-once delivery can be applied
exactly-once per consumer, and replay can be safely re-applied without
double side effects.

Ownership: Event Bus (single writer). Consumers read/ack.
"""

from __future__ import annotations

import threading
from typing import DefaultDict, Dict, Optional, Set
from collections import defaultdict


class IdempotencyStore:
    """Thread-safe in-memory idempotency key registry.

    Future: replace backing with the durable Event Store (Phase 3) and
    snapshot store. This is a deterministic, backward-compatible shim.
    """

    def __init__(self) -> None:
        self._lock = threading.RLock()
        # consumer -> topic -> set of consumed idempotency keys
        self._seen: DefaultDict[str, DefaultDict[str, Set[str]]] = defaultdict(
            lambda: defaultdict(set)
        )

    def already_processed(self, consumer: str, topic: str, idempotency_key: str) -> bool:
        with self._lock:
            return idempotency_key in self._seen[consumer][topic]

    def mark_processed(
        self, consumer: str, topic: str, idempotency_key: str
    ) -> bool:
        """Return True if this key is NEW (first time), False if duplicate."""
        with self._lock:
            bucket = self._seen[consumer][topic]
            if idempotency_key in bucket:
                return False
            bucket.add(idempotency_key)
            return True

    def snapshot(self) -> Dict[str, Dict[str, Dict[str, bool]]]:
        with self._lock:
            return {
                consumer: {
                    topic: {k: True for k in keys}
                    for topic, keys in topics.items()
                }
                for consumer, topics in self._seen.items()
            }

    def clear(self) -> None:
        with self._lock:
            self._seen.clear()
