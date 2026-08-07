"""Enterprise Event Bus — dead-letter queue.

Owns events that exhausted retries. DLQ is a bounded, ordered store.

Ownership: Event Bus.
"""

from __future__ import annotations

import threading
from typing import Any, Dict, List


class DeadLetterQueue:
    """Bounded dead-letter store for undeliverable events."""

    def __init__(self, max_size: int = 10000) -> None:
        self._lock = threading.RLock()
        self._max_size = max_size
        self._items: List[Dict[str, Any]] = []

    def push(self, record: Dict[str, Any], reason: str) -> None:
        with self._lock:
            if len(self._items) >= self._max_size:
                self._items.pop(0)
            item = dict(record)
            item["_dlq_reason"] = reason
            item["_dlq_at"] = __import__("time").time()
            self._items.append(item)

    def drain(self) -> List[Dict[str, Any]]:
        with self._lock:
            items = self._items
            self._items = []
            return items

    def size(self) -> int:
        with self._lock:
            return len(self._items)

    def snapshot(self) -> List[Dict[str, Any]]:
        with self._lock:
            return list(self._items)
