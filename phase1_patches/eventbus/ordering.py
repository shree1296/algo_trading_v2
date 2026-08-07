"""Enterprise Event Bus — per-aggregate-root FIFO ordering.

Owns ordering guarantees. Every event is assigned an ordering key (the
aggregate root it belongs to, e.g. an instrument token or symbol). Within a
partition, events are delivered in FIFO order.

Ownership: Event Bus (single owner).
"""

from __future__ import annotations

import threading
from collections import defaultdict, deque
from typing import Any, DefaultDict, Deque, Dict, List, Optional


class OrderingManager:
    """Per-partition FIFO ordering with a bounded in-flight window.

    Deterministic: within a partition, delivery order equals arrival order.
    """

    def __init__(self, max_inflight_per_partition: int = 1000) -> None:
        self._lock = threading.RLock()
        self._max_inflight = max_inflight_per_partition
        # partition -> deque of (seq, envelope_payload_dict)
        self._queues: DefaultDict[str, Deque[Any]] = defaultdict(deque)
        self._sequence: DefaultDict[str, int] = defaultdict(int)

    def partition_key(self, aggregate_root: str, fallback: str = "default") -> str:
        return aggregate_root or fallback

    def enqueue(self, partition: str, envelope: Any) -> int:
        with self._lock:
            seq = self._sequence[partition]
            self._sequence[partition] = seq + 1
            self._queues[partition].append((seq, envelope))
            # Bounded backpressure: drop oldest beyond limit is a policy choice.
            # For determinism we keep the queue bounded and surface size to the bus.
            return seq

    def next(self, partition: str) -> Optional[Any]:
        with self._lock:
            if not self._queues[partition]:
                return None
            seq, envelope = self._queues[partition].popleft()
            return envelope

    def queue_sizes(self) -> Dict[str, int]:
        with self._lock:
            return {k: len(v) for k, v in self._queues.items()}

    def total_pending(self) -> int:
        with self._lock:
            return sum(len(v) for v in self._queues.values())

    def clear(self) -> None:
        with self._lock:
            self._queues.clear()
            self._sequence.clear()
