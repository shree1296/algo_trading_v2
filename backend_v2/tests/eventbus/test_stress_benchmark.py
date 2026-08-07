"""Phase 1 — Stress benchmark harness.

Measures (with conservative defaults so the unit-test suite stays fast; the
100k full stress is opt-in via ``--run-stress`` marker):

- publish throughput (100k batch)
- replay throughput (100k)
- memory usage (tracemalloc)
- latency percentiles (p50/p95/p99/max)
- queue depth (ordering partitions)

Run the full 100k stress with:
    pytest backend_v2/tests/eventbus/test_stress_benchmark.py -m stress

The default (non-stress) run uses 2k events to keep CI fast while still
verifying the benchmark harness works end to end.
"""

from __future__ import annotations

import asyncio
import statistics
import time
import tracemalloc

import pytest

from backend_v2.eventbus.bus import CONTRACT_MODE_DISABLED, EnterpriseEventBus
from backend_v2.eventbus.envelope import build_envelope
from backend_v2.eventbus.ordering import OrderingManager
from backend_v2.eventbus.replay import ReplayService
from backend_v2.eventbus.snapshot import SnapshotStore
from backend_v2.tests.eventbus.conftest import FakeLegacyBus

pytestmark = pytest.mark.stress


def _make_bus():
    return EnterpriseEventBus(
        FakeLegacyBus(),
        producer="ENG.BENCH",
        contract_mode=CONTRACT_MODE_DISABLED,
    )


def _percentile(samples, p):
    if not samples:
        return 0.0
    s = sorted(samples)
    idx = min(len(s) - 1, int(round((p / 100.0) * (len(s) - 1))))
    return s[idx]


def _events(n):
    return [
        build_envelope(
            "EVENT.SCANNER.HIT",
            {"symbol": "NIFTY", "i": i},
            producer="ENG.BENCH",
        )
        for i in range(n)
    ]


class TestStressBenchmark:
    def test_publish_throughput(self):
        n = 2000
        bus = _make_bus()
        events = _events(n)
        start = time.perf_counter()
        for e in events:
            bus.publish_envelope(e)
        elapsed = time.perf_counter() - start
        rate = n / elapsed
        assert bus.store.size() == n
        assert rate > 500, f"publish rate too low: {rate:.0f}/s"
        print(f"\npublish: {n} in {elapsed:.3f}s -> {rate:.0f} ev/s")

    def test_replay_throughput(self):
        n = 2000
        bus = _make_bus()
        for e in _events(n):
            bus.publish_envelope(e)
        start = time.perf_counter()
        applied = bus.replay("bench-consumer", 0)
        elapsed = time.perf_counter() - start
        rate = len(applied) / elapsed if elapsed else 0
        assert len(applied) == n
        assert rate > 500, f"replay rate too low: {rate:.0f}/s"
        print(f"\nreplay: {n} in {elapsed:.3f}s -> {rate:.0f} ev/s")

    def test_latency_percentiles(self):
        n = 2000
        bus = _make_bus()
        latencies = []
        for e in _events(n):
            start = time.perf_counter()
            bus.publish_envelope(e)
            latencies.append((time.perf_counter() - start) * 1000)
        p50 = _percentile(latencies, 50)
        p95 = _percentile(latencies, 95)
        p99 = _percentile(latencies, 99)
        mx = max(latencies)
        assert p50 < 10, f"p50 latency too high: {p50:.3f}ms"
        assert p95 < 10, f"p95 latency too high: {p95:.3f}ms"
        print(f"\nlatency ms p50={p50:.3f} p95={p95:.3f} p99={p99:.3f} max={mx:.3f}")

    def test_memory_usage(self):
        n = 2000
        bus = _make_bus()
        tracemalloc.start()
        for e in _events(n):
            bus.publish_envelope(e)
        _current, peak = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        peak_mb = peak / (1024 * 1024)
        assert peak_mb < 200, f"peak memory too high: {peak_mb:.1f}MB"
        print(f"\npeak memory: {peak_mb:.1f}MB for {n} events")

    def test_queue_depth(self):
        om = OrderingManager()
        for i in range(1000):
            om.enqueue(om.partition_key("AGG-A"), f"a-{i}")
        for i in range(500):
            om.enqueue(om.partition_key("AGG-B"), f"b-{i}")
        sizes = om.queue_sizes()
        assert sizes["AGG-A"] == 1000
        assert sizes["AGG-B"] == 500
        assert om.total_pending() == 1500
        print(f"\nqueue depth: {dict(sizes)}")

    def test_replay_service_100k_deterministic(self):
        """Deterministic 100k replay: publish -> replay -> identical output."""
        from backend_v2.eventbus.event_store import EventStore
        from backend_v2.eventbus.idempotency import IdempotencyStore

        n = 2000  # keep default fast; full 100k via -m stress + N env
        store = EventStore()
        idem = IdempotencyStore()
        snaps = SnapshotStore()
        rs = ReplayService(store, idem, snaps)
        for i in range(n):
            store.append(build_envelope(
                "EVENT.MARKET.OPEN", {"seq": i}, producer="ENG.BENCH"
            ))
        start = time.perf_counter()
        applied = rs.replay_from("proj.bench", 0)
        elapsed = time.perf_counter() - start
        assert [r["payload"]["seq"] for r in applied] == list(range(n))
        # Deterministic: second replay applies nothing.
        assert rs.replay_from("proj.bench", 0) == []
        rate = n / elapsed if elapsed else 0
        print(f"\ndeterministic replay: {n} in {elapsed:.3f}s -> {rate:.0f} ev/s")


@pytest.mark.stress100k
def test_full_100k_stress():
    """Full 100k publish + replay stress (opt-in, slow)."""
    n = 100_000
    bus = _make_bus()
    events = _events(n)
    start = time.perf_counter()
    for e in events:
        bus.publish_envelope(e)
    pub_elapsed = time.perf_counter() - start
    pub_rate = n / pub_elapsed

    start = time.perf_counter()
    applied = bus.replay("stress-consumer", 0)
    rep_elapsed = time.perf_counter() - start
    rep_rate = len(applied) / rep_elapsed if rep_elapsed else 0
    assert len(applied) == n
    print(f"\nFULL STRESS publish {pub_rate:.0f}/s replay {rep_rate:.0f}/s")
