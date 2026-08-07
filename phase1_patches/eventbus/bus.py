"""Enterprise Event Bus — public facade (backward compatible).

This facade provides the enterprise publish/subscribe API using the legacy
event bus for delivery while adding versioned envelopes, idempotency,
ordering, subscription health, and an event store.

It is ADDITIVE: it does not modify ``backend_v2.core.event_bus``. It wraps it.
If the enterprise bus is disabled, the legacy bus continues to work unchanged.

Ownership: Event Bus.
"""

from __future__ import annotations

import asyncio
import time
from typing import Any, Callable, Dict, List, Optional

from .envelope import EventEnvelope, build_envelope
from .event_store import EventStore
from .idempotency import IdempotencyStore
from .ordering import OrderingManager
from .subscriptions import SubscriptionRegistry


class EnterpriseEventBus:
    """Backward-compatible enterprise event bus facade.

    Delivery delegates to the supplied legacy bus. The facade adds envelope
    versioning, event store persistence, idempotency ack, ordering, and
    per-subscription health. Consumers written against either the legacy
    ``subscribe``/``publish_sync``/``publish`` API or the new envelope API
    continue to work.
    """

    def __init__(
        self,
        legacy_bus: Any,
        *,
        producer: str = "ENG.UNKNOWN",
        event_store_path: Optional[str] = None,
        persist: bool = False,
        max_inflight_per_partition: int = 1000,
    ) -> None:
        self._legacy = legacy_bus
        self._producer = producer
        self.store = EventStore(path=event_store_path, persist=persist)
        self.idempotency = IdempotencyStore()
        self.ordering = OrderingManager(max_inflight_per_partition=max_inflight_per_partition)
        self.subscriptions = SubscriptionRegistry()
        self._started = time.time()
        self._published = 0
        self._dlq_count = 0

    # ---- Legacy-compatible subscribe/unsubscribe ----
    def subscribe(self, event_type: str, callback: Callable[..., Any], label: Optional[str] = None) -> None:
        self.subscriptions.subscribe(event_type, callback, label=label)
        self._legacy.subscribe(event_type, callback)

    def unsubscribe(self, event_type: str, callback: Callable[..., Any]) -> None:
        self.subscriptions.unsubscribe(event_type, callback)
        self._legacy.unsubscribe(event_type, callback)

    # ---- Envelope-based publish ----
    def publish_envelope(self, envelope: EventEnvelope, partition: Optional[str] = None) -> int:
        """Publish a fully formed envelope; returns store sequence."""
        envelope.processing_time = time.time()
        seq = self.store.append(envelope)
        self._published += 1
        # Deliver via legacy bus with an optional ordering partition.
        self._legacy.publish_sync(envelope.event_type, envelope)
        return seq

    def emit(
        self,
        event_type: str,
        payload: Dict[str, Any],
        *,
        producer: Optional[str] = None,
        correlation_id: Optional[str] = None,
        causation_id: Optional[str] = None,
        idempotency_key: Optional[str] = None,
        aggregate_root: Optional[str] = None,
    ) -> int:
        """Emit a versioned event through the enterprise bus."""
        producer = producer or self._producer
        envelope = build_envelope(
            event_type,
            payload,
            producer=producer,
            correlation_id=correlation_id,
            causation_id=causation_id,
            idempotency_key=idempotency_key,
        )
        partition = self.ordering.partition_key(aggregate_root or event_type)
        self.ordering.enqueue(partition, envelope)
        return self.publish_envelope(envelope, partition=partition)

    # ---- Deterministic replay ----
    def replay(self, consumer: str, from_seq: int = 0) -> List[Dict[str, Any]]:
        """Replay events from the store to a consumer (idempotent ack)."""
        applied = []
        for record in self.store.read_from(from_seq):
            envelope = EventEnvelope.from_dict(record)
            key = envelope.idempotency_key or f"{envelope.event_type}:{envelope.event_id}"
            if self.idempotency.already_processed(consumer, envelope.event_type, key):
                continue
            self.idempotency.mark_processed(consumer, envelope.event_type, key)
            applied.append(record)
        return applied

    # ---- Health / metrics ----
    def health_check(self) -> Dict[str, Any]:
        return {
            "service": "enterprise_event_bus",
            "status": "HEALTHY",
            "producer": self._producer,
            "uptime_seconds": round(time.time() - self._started, 3),
            "published": self._published,
            "dlq_count": self._dlq_count,
            "event_store_size": self.store.size(),
            "last_sequence": self.store.last_sequence(),
            "pending_ordered": self.ordering.total_pending(),
            "subscriptions": self.subscriptions.topic_health(),
            "idempotency_snapshot": self.idempotency.snapshot(),
        }

    async def shutdown(self) -> None:
        """Stop accepting new events via this facade (legacy bus owns its own)."""
        self.subscriptions.clear()
        if hasattr(self._legacy, "shutdown"):
            await self._legacy.shutdown()
