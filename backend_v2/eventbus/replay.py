"""Enterprise Event Bus — replay service.

Reconstructs state for a consumer by snapshot + log replay. Deterministic:
replay applies events in store sequence order with idempotent ack.

Ownership: Event Bus (replay).
"""

from __future__ import annotations

from typing import Any, Dict, List

from .event_store import EventStore
from .idempotency import IdempotencyStore
from .snapshot import SnapshotStore


class ReplayService:
    """Replay engine: snapshot restore + ordered log re-apply."""

    def __init__(
        self,
        store: EventStore,
        idempotency: IdempotencyStore,
        snapshots: SnapshotStore,
    ) -> None:
        self._store = store
        self._idempotency = idempotency
        self._snapshots = snapshots

    def restore_snapshot(self, key: str) -> Dict[str, Any] | None:
        return self._snapshots.get(key)

    def replay_from(self, consumer: str, from_seq: int = 0) -> List[Dict[str, Any]]:
        applied: List[Dict[str, Any]] = []
        for record in self._store.read_from(from_seq):
            event_type = record.get("event_type", "")
            event_id = record.get("event_id", "")
            idem_key = record.get("idempotency_key") or f"{event_type}:{event_id}"
            if self._idempotency.already_processed(consumer, event_type, idem_key):
                continue
            self._idempotency.mark_processed(consumer, event_type, idem_key)
            applied.append(record)
        return applied

    def snapshot_summary(self) -> Dict[str, Any]:
        return {"snapshot_keys": self._snapshots.keys(), "count": len(self._snapshots.keys())}
