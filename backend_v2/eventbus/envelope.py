"""Enterprise Event Bus — versioned envelope contract.

Phase 1: Enterprise Event Bus.
This module defines the versioned event envelope used by all producers and
consumers. It is additive and backward compatible: it does not modify the
existing in-memory ``backend_v2.core.event_bus``.

Every event carries identity, lineage (correlation/causation), versioning,
and idempotency so that replay, ordering, and exactly-once/at-least-once
consumption are deterministic.

Ownership: Event Bus (single owner). Schema versioning owned by the Event
Schema Registry (architecture). No business logic payload semantics live here.
"""

from __future__ import annotations

import time
import uuid
from dataclasses import dataclass, field
from typing import Any, Dict, Optional


@dataclass(frozen=True)
class EventEnvelope:
    """Versioned, immutable event envelope.

    Fields (contract, per EVENT_SCHEMA_REGISTRY):
      event_type        - namespaced (e.g. "EVENT.SCANNER.CANDIDATE")
      event_version     - semver of this event's payload schema lineage
      schema_version    - canonical schema registry version the payload conforms to
      event_id          - globally unique id for this emission
      idempotency_key   - dedupe key (stable across retries of the same logical event)
      producer          - owning engine id (e.g. "ENG.SCANNER")
      event_time        - wall-clock time of occurrence (epoch seconds)
      processing_time   - time the bus persisted/processed it (epoch seconds)
      correlation_id    - trace id grouping a causal chain
      causation_id      - id of the event that caused this one (None for roots)
      payload           - domain payload (validated against the schema registry)
    """

    event_type: str
    event_version: str = "1.0.0"
    schema_version: str = "1"
    event_id: str = field(default_factory=lambda: uuid.uuid4().hex)
    idempotency_key: Optional[str] = None
    producer: str = "UNKNOWN"
    event_time: float = field(default_factory=time.time)
    processing_time: Optional[float] = None
    correlation_id: Optional[str] = None
    causation_id: Optional[str] = None
    payload: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        # Deterministic identity.
        if self.idempotency_key is None:
            object.__setattr__(
                self, "idempotency_key", f"{self.producer}:{self.event_type}:{self.event_id}"
            )

    def to_dict(self) -> Dict[str, Any]:
        return {
            "event_type": self.event_type,
            "event_version": self.event_version,
            "schema_version": self.schema_version,
            "event_id": self.event_id,
            "idempotency_key": self.idempotency_key,
            "producer": self.producer,
            "event_time": self.event_time,
            "processing_time": self.processing_time,
            "correlation_id": self.correlation_id,
            "causation_id": self.causation_id,
            "payload": self.payload,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "EventEnvelope":
        return cls(
            event_type=data["event_type"],
            event_version=data.get("event_version", "1.0.0"),
            schema_version=data.get("schema_version", "1"),
            event_id=data.get("event_id", uuid.uuid4().hex),
            idempotency_key=data.get("idempotency_key"),
            producer=data.get("producer", "UNKNOWN"),
            event_time=data.get("event_time", time.time()),
            processing_time=data.get("processing_time"),
            correlation_id=data.get("correlation_id"),
            causation_id=data.get("causation_id"),
            payload=data.get("payload", {}),
        )


def build_envelope(
    event_type: str,
    payload: Dict[str, Any],
    *,
    producer: str,
    event_version: str = "1.0.0",
    schema_version: str = "1",
    correlation_id: Optional[str] = None,
    causation_id: Optional[str] = None,
    idempotency_key: Optional[str] = None,
) -> EventEnvelope:
    """Convenience factory for emitting a versioned envelope."""
    return EventEnvelope(
        event_type=event_type,
        event_version=event_version,
        schema_version=schema_version,
        producer=producer,
        correlation_id=correlation_id,
        causation_id=causation_id,
        idempotency_key=idempotency_key,
        payload=payload,
    )
