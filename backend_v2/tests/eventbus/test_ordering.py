"""Phase 1 — Ordering tests.

Validates per-aggregate-root FIFO ordering. FIFO is guaranteed WITHIN an
aggregate root/partition, but NOT globally across different aggregates.
Different aggregates may be delivered independently/concurrently.
"""

from __future__ import annotations

from backend_v2.eventbus.ordering import OrderingManager
from backend_v2.eventbus.partition import partition_for


class TestOrderingManager:
    def test_fifo_within_single_partition(self):
        om = OrderingManager()
        p = om.partition_key("AGG-A")
        seqs = [om.enqueue(p, f"msg-{i}") for i in range(5)]
        assert seqs == [0, 1, 2, 3, 4]
        delivered = []
        while True:
            item = om.next(p)
            if item is None:
                break
            delivered.append(item)
        assert delivered == ["msg-0", "msg-1", "msg-2", "msg-3", "msg-4"]

    def test_aggregate_a_and_b_are_independent(self):
        """Aggregate A (1..5) and Aggregate B (1..3) may interleave.

        FIFO is only guaranteed within each aggregate, not globally.
        """
        om = OrderingManager()
        pa = om.partition_key("AGG-A")
        pb = om.partition_key("AGG-B")
        # Interleave enqueues across aggregates.
        om.enqueue(pa, "A1")
        om.enqueue(pb, "B1")
        om.enqueue(pa, "A2")
        om.enqueue(pb, "B2")
        om.enqueue(pa, "A3")
        om.enqueue(pa, "A4")
        om.enqueue(pb, "B3")
        om.enqueue(pa, "A5")

        # Per-aggregate FIFO preserved.
        delivered_a = []
        while True:
            item = om.next(pa)
            if item is None:
                break
            delivered_a.append(item)
        assert delivered_a == ["A1", "A2", "A3", "A4", "A5"]

        delivered_b = []
        while True:
            item = om.next(pb)
            if item is None:
                break
            delivered_b.append(item)
        assert delivered_b == ["B1", "B2", "B3"]

    def test_sequences_are_per_partition(self):
        om = OrderingManager()
        assert om.enqueue(om.partition_key("A"), "a0") == 0
        assert om.enqueue(om.partition_key("B"), "b0") == 0
        assert om.enqueue(om.partition_key("A"), "a1") == 1

    def test_queue_sizes_and_total_pending(self):
        om = OrderingManager()
        om.enqueue(om.partition_key("A"), "a")
        om.enqueue(om.partition_key("A"), "a2")
        om.enqueue(om.partition_key("B"), "b")
        assert om.queue_sizes() == {"A": 2, "B": 1}
        assert om.total_pending() == 3

    def test_clear(self):
        om = OrderingManager()
        om.enqueue(om.partition_key("A"), "a")
        om.clear()
        assert om.total_pending() == 0


class TestPartitionFor:
    def test_deterministic(self):
        assert partition_for("AGG-A") == partition_for("AGG-A")
        assert partition_for("AGG-B") == partition_for("AGG-B")

    def test_single_partition_always_zero(self):
        assert partition_for("anything", num_partitions=1) == 0

    def test_within_bounds(self):
        for i in range(100):
            idx = partition_for(f"AGG-{i}", num_partitions=16)
            assert 0 <= idx < 16
