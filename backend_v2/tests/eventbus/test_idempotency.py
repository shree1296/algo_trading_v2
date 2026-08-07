"""Phase 1 — Idempotency tests.

Validates that the same ``idempotency_key`` published multiple times only
executes once per consumer (dedupe).
"""

from __future__ import annotations

from backend_v2.eventbus.idempotency import IdempotencyStore


class TestIdempotencyStore:
    def test_first_time_is_new(self):
        store = IdempotencyStore()
        assert store.mark_processed("consumer-1", "EVENT.MARKET.OPEN", "k-1") is True

    def test_duplicate_is_not_new(self):
        store = IdempotencyStore()
        store.mark_processed("consumer-1", "EVENT.MARKET.OPEN", "k-1")
        assert store.mark_processed("consumer-1", "EVENT.MARKET.OPEN", "k-1") is False
        assert store.already_processed("consumer-1", "EVENT.MARKET.OPEN", "k-1") is True

    def test_same_key_different_consumer_is_new(self):
        store = IdempotencyStore()
        store.mark_processed("consumer-1", "T", "k-1")
        assert store.mark_processed("consumer-2", "T", "k-1") is True

    def test_same_key_different_topic_is_new(self):
        store = IdempotencyStore()
        store.mark_processed("c", "TOPIC-A", "k-1")
        assert store.mark_processed("c", "TOPIC-B", "k-1") is True

    def test_snapshot(self):
        store = IdempotencyStore()
        store.mark_processed("c", "T", "k-1")
        store.mark_processed("c", "T", "k-2")
        snap = store.snapshot()
        assert snap["c"]["T"] == {"k-1": True, "k-2": True}

    def test_clear(self):
        store = IdempotencyStore()
        store.mark_processed("c", "T", "k-1")
        store.clear()
        assert store.already_processed("c", "T", "k-1") is False
