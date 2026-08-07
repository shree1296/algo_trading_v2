"""Enterprise Event Bus — Phase 1.

A durable, versioned, replayable, idempotent, ordered, dead-lettered,
backpressured event bus. Additive and backward compatible with
``backend_v2.core.event_bus``.

Ownership: Event Bus (single owner). No business logic lives here.
"""

from .bus import CONTRACT_MODE_DISABLED, CONTRACT_MODE_STRICT, CONTRACT_MODE_WARN, EnterpriseEventBus
from .dead_letter import DeadLetterQueue
from .envelope import EventEnvelope, build_envelope
from .event_contract_registry import EventContractRegistry
from .event_store import EventStore
from .idempotency import IdempotencyStore
from .metrics import EventBusMetrics
from .ordering import OrderingManager
from .partition import partition_for
from .replay import ReplayService
from .retry import RetryPolicy
from .router import Router
from .snapshot import SnapshotStore
from .subscriptions import SubscriptionRegistry

__all__ = [
    "EnterpriseEventBus",
    "CONTRACT_MODE_STRICT",
    "CONTRACT_MODE_WARN",
    "CONTRACT_MODE_DISABLED",
    "DeadLetterQueue",
    "EventEnvelope",
    "build_envelope",
    "EventContractRegistry",
    "EventStore",
    "IdempotencyStore",
    "EventBusMetrics",
    "OrderingManager",
    "partition_for",
    "ReplayService",
    "RetryPolicy",
    "Router",
    "SnapshotStore",
    "SubscriptionRegistry",
]
