"""Enterprise Event Bus — metrics.

Per-event metrics and counters for observability.

Ownership: Event Bus.
"""

from __future__ import annotations

import threading
from collections import defaultdict
from typing import Any, Dict


class EventBusMetrics:
    """Thread-safe counters per event type."""

    def __init__(self) -> None:
        self._lock = threading.RLock()
        self._published: Dict[str, int] = defaultdict(int)
        self._delivered: Dict[str, int] = defaultdict(int)
        self._failed: Dict[str, int] = defaultdict(int)
        self._dlq: Dict[str, int] = defaultdict(int)

    def record_published(self, event_type: str) -> None:
        with self._lock:
            self._published[event_type] += 1

    def record_delivered(self, event_type: str) -> None:
        with self._lock:
            self._delivered[event_type] += 1

    def record_failed(self, event_type: str) -> None:
        with self._lock:
            self._failed[event_type] += 1

    def record_dlq(self, event_type: str) -> None:
        with self._lock:
            self._dlq[event_type] += 1

    def snapshot(self) -> Dict[str, Any]:
        with self._lock:
            return {
                "published": dict(self._published),
                "delivered": dict(self._delivered),
                "failed": dict(self._failed),
                "dlq": dict(self._dlq),
            }

    def totals(self) -> Dict[str, int]:
        with self._lock:
            return {
                "published": sum(self._published.values()),
                "delivered": sum(self._delivered.values()),
                "failed": sum(self._failed.values()),
                "dlq": sum(self._dlq.values()),
            }
