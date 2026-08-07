"""Phase 1 — Event Store tests.

Validates the append-only durable log: append, read, sequence, persistence,
and determinism.
"""

from __future__ import annotations

import os

from backend_v2.eventbus.envelope import build_envelope
from backend_v2.eventbus.event_store import EventStore


def _env(event_type="EVENT.MARKET.OPEN", producer="ENG.MARKET.DATA", **payload):
    return build_envelope(event_type, payload, producer=producer)


class TestEventStore:
    def test_append_returns_monotonic_sequence(self):
        store = EventStore()
        assert store.append(_env()) == 0
        assert store.append(_env()) == 1
        assert store.append(_env()) == 2
        assert store.size() == 3
        assert store.last_sequence() == 2

    def test_read_all_preserves_order(self):
        store = EventStore()
        store.append(_env(event_type="EVENT.MARKET.OPEN", market="A"))
        store.append(_env(event_type="EVENT.MARKET.OPEN", market="B"))
        store.append(_env(event_type="EVENT.MARKET.OPEN", market="C"))
        events = store.read_all()
        assert [e["payload"]["market"] for e in events] == ["A", "B", "C"]

    def test_read_from_offset(self):
        store = EventStore()
        for i in range(5):
            store.append(_env(market=i))
        events = store.read_from(3)
        assert [e["payload"]["market"] for e in events] == [3, 4]

    def test_sequence_is_persisted_in_record(self):
        store = EventStore()
        store.append(_env())
        store.append(_env())
        records = store.read_all()
        assert [r["_seq"] for r in records] == [0, 1]

    def test_persistence_to_jsonl(self, event_store_path):
        store = EventStore(path=event_store_path, persist=True)
        store.append(_env(market="NIFTY"))
        store.append(_env(market="BANKNIFTY"))
        assert os.path.exists(event_store_path)
        with open(event_store_path, "r", encoding="utf-8") as fh:
            lines = [l for l in fh if l.strip()]
        assert len(lines) == 2
        assert '"market": "NIFTY"' in lines[0]

    def test_clear(self):
        store = EventStore()
        store.append(_env())
        store.clear()
        assert store.size() == 0
        assert store.read_all() == []

    def test_deterministic_sequence_across_instances(self):
        a, b = EventStore(), EventStore()
        for i in range(3):
            a.append(_env(market=i))
            b.append(_env(market=i))
        assert [r["_seq"] for r in a.read_all()] == [r["_seq"] for r in b.read_all()]
