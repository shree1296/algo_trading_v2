"""Enterprise Event Bus — public facade (backward compatible).

This facade provides the enterprise publish/subscribe API using the legacy
event bus for delivery while adding versioned envelopes, idempotency,
ordering, subscription health, an event store, contract validation against
the governance ``EVENT_SCHEMA_REGISTRY``, retry, and a dead-letter queue.

It is ADDITIVE: it does not modify ``backend_v2.core.event_bus``. It wraps it.
If the enterprise bus is disabled, the legacy bus continues to work unchanged.

Ownership: Event Bus. Schema versioning owned by the Event Schema Registry.
"""

from __future__ import annotations

import time
from typing import Any, Callable, Dict, List, Optional

from .dead_letter import DeadLetterQueue
from .envelope import EventEnvelope, build_envelope
from .event_contract_registry import EventContractRegistry
from .event_store import EventStore
from .idempotency import IdempotencyStore
from .metrics import EventBusMetrics
from .ordering import OrderingManager
from .retry import RetryPolicy
from .subscriptions import SubscriptionRegistry

# Configurable contract-validation behavior.
CONTRACT_MODE_STRICT = "STRICT"      # reject invalid envelopes (raise / no publish)
CONTRACT_MODE_WARN = "WARN"          # record metric + warning, still publish
CONTRACT_MODE_DISABLED = "DISABLED"  # skip validation entirely


class EnterpriseEventBus:
    """Backward-compatible enterprise event bus facade.

    Delivery delegates to the supplied legacy bus. The facade adds envelope
    versioning, event store persistence, idempotency ack, ordering,
    per-subscription health, contract validation against the governance
    EVENT_SCHEMA_REGISTRY, retry, and a dead-letter queue. Consumers written
    against either the legacy ``subscribe``/``publish_sync``/``publish`` API
    or the new envelope API continue to work.
    """

    def __init__(
        self,
        legacy_bus: Any,
        *,
        producer: str = "ENG.UNKNOWN",
        event_store_path: Optional[str] = None,
        persist: bool = False,
        max_inflight_per_partition: int = 1000,
        enable_contract_validation: bool = True,
        contract_mode: str = CONTRACT_MODE_WARN,
        contract_registry: Optional[EventContractRegistry] = None,
        retry_policy: Optional[RetryPolicy] = None,
        dlq_max_size: int = 10000,
    ) -> None:
        self._legacy = legacy_bus
        self._producer = producer
        self.contracts = contract_registry or EventContractRegistry()
        self.enable_contract_validation = bool(enable_contract_validation)
        self.contract_mode = contract_mode.upper()
        if self.contract_mode not in (CONTRACT_MODE_STRICT, CONTRACT_MODE_WARN, CONTRACT_MODE_DISABLED):
            self.contract_mode = CONTRACT_MODE_WARN
        self.store = EventStore(path=event_store_path, persist=persist)
        self.idempotency = IdempotencyStore()
        self.ordering = OrderingManager(max_inflight_per_partition=max_inflight_per_partition)
        self.subscriptions = SubscriptionRegistry()
        self.dlq = DeadLetterQueue(max_size=dlq_max_size)
        self.retry_policy = retry_policy or RetryPolicy()
        self.metrics = EventBusMetrics()
        self._started = time.time()
        self._published = 0
        self._dlq_count = 0
        self._rejected_count = 0
        self._last_validation_findings: List[str] = []

    # ---- Legacy-compatible subscribe/unsubscribe ----
    def subscribe(self, event_type: str, callback: Callable[..., Any], label: Optional[str] = None) -> None:
        self.subscriptions.subscribe(event_type, callback, label=label)
        self._legacy.subscribe(event_type, callback)

    def unsubscribe(self, event_type: str, callback: Callable[..., Any]) -> None:
        self.subscriptions.unsubscribe(event_type, callback)
        self._legacy.unsubscribe(event_type, callback)

    # ---- Contract validation ----
    def validate_envelope(self, envelope: EventEnvelope) -> List[str]:
        """Validate an envelope against the governance EVENT_SCHEMA_REGISTRY.

        Returns a list of violation messages (empty == valid). When contract
        validation is disabled, returns [].
        """
        if not self.enable_contract_validation or self.contract_mode == CONTRACT_MODE_DISABLED:
            return []
        return self.contracts.validate_envelope(envelope)

    def _handle_validation(self, envelope: EventEnvelope, violations: List[str]) -> bool:
        """Apply the configured contract mode. Returns True if publish proceeds."""
        if not violations:
            return True
        self._last_validation_findings = list(violations)
        if self.contract_mode == CONTRACT_MODE_STRICT:
            self._rejected_count += 1
            self.metrics.record_failed(envelope.event_type)
            return False
        # WARN: record metric/finding, still publish.
        self.metrics.record_failed(envelope.event_type)
        return True

    # ---- Envelope-based publish ----
    def publish_envelope(self, envelope: EventEnvelope, partition: Optional[str] = None) -> int:
        """Publish a fully formed envelope; returns store sequence.

        In STRICT mode, an invalid envelope is rejected (returns -1 and is not
        published). In WARN mode, validation findings are recorded and the
        envelope is still published. Delivery is attempted with retry; on
        exhausting retries the record is moved to the DLQ.
        """
        violations = self.validate_envelope(envelope)
        if violations:
            self._last_validation_findings = list(violations)
            if not self._handle_validation(envelope, violations):
                return -1

        object.__setattr__(envelope, "processing_time", time.time())
        seq = self.store.append(envelope)
        self._published += 1
        self.metrics.record_published(envelope.event_type)

        # Deliver via legacy bus with retry -> DLQ.
        if not self._deliver_with_retry(envelope):
            record = envelope.to_dict()
            record["_seq"] = seq
            self.dlq.push(record, "delivery_failed_after_retries")
            self._dlq_count += 1
            self.metrics.record_dlq(envelope.event_type)
        else:
            self.metrics.record_delivered(envelope.event_type)
        return seq

    def _deliver_with_retry(self, envelope: EventEnvelope) -> bool:
        """Deliver synchronously with retry; True if delivered, False if DLQ."""
        attempt = 1
        while True:
            try:
                if hasattr(self._legacy, "publish_sync"):
                    self._legacy.publish_sync(envelope.event_type, envelope)
                else:
                    self._legacy.publish(envelope.event_type, envelope)
                return True
            except Exception:
                if not self.retry_policy.should_retry(attempt):
                    return False
                delay = self.retry_policy.delay_ms(attempt) / 1000.0
                time.sleep(delay)
                attempt += 1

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
            "rejected": self._rejected_count,
            "dlq_count": self._dlq_count,
            "event_store_size": self.store.size(),
            "last_sequence": self.store.last_sequence(),
            "pending_ordered": self.ordering.total_pending(),
            "subscriptions": self.subscriptions.topic_health(),
            "idempotency_snapshot": self.idempotency.snapshot(),
            "contract_validation": {
                "enabled": self.enable_contract_validation,
                "mode": self.contract_mode,
                "registry_available": self.contracts.available,
                "registered_events": len(self.contracts.registered_event_ids()),
            },
            "metrics": self.metrics.totals(),
            "last_validation_findings": list(self._last_validation_findings),
        }

    async def shutdown(self) -> None:
        """Stop accepting new events via this facade (legacy bus owns its own)."""
        self.subscriptions.clear()
        if hasattr(self._legacy, "shutdown"):
            await self._legacy.shutdown()
