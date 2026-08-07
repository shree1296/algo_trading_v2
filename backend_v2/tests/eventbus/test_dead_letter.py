"""Phase 1 — Dead-letter queue tests.

Validates the bounded DLQ: push, drain, size, snapshot, and reason/at metadata.
"""

from __future__ import annotations

from backend_v2.eventbus.dead_letter import DeadLetterQueue


class TestDeadLetterQueue:
    def test_push_and_size(self):
        dlq = DeadLetterQueue()
        dlq.push({"event_id": "1"}, "delivery_failed_after_retries")
        dlq.push({"event_id": "2"}, "validation_failed")
        assert dlq.size() == 2

    def test_push_adds_reason_and_timestamp(self):
        dlq = DeadLetterQueue()
        dlq.push({"event_id": "1"}, "boom")
        item = dlq.snapshot()[0]
        assert item["_dlq_reason"] == "boom"
        assert "_dlq_at" in item

    def test_drain_empties_and_returns_items(self):
        dlq = DeadLetterQueue()
        dlq.push({"event_id": "1"}, "r1")
        dlq.push({"event_id": "2"}, "r2")
        drained = dlq.drain()
        assert len(drained) == 2
        assert dlq.size() == 0

    def test_bounded_max_size_evicts_oldest(self):
        dlq = DeadLetterQueue(max_size=3)
        for i in range(5):
            dlq.push({"event_id": str(i)}, f"r{i}")
        assert dlq.size() == 3
        # Oldest (0, 1) evicted; newest (2, 3, 4) remain.
        ids = [item["event_id"] for item in dlq.snapshot()]
        assert ids == ["2", "3", "4"]

    def test_snapshot_returns_copy(self):
        dlq = DeadLetterQueue()
        dlq.push({"event_id": "1"}, "r")
        snap = dlq.snapshot()
        # The returned list is a copy: mutating it does not affect the store.
        snap.clear()
        assert dlq.size() == 1
