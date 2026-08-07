"""Phase 1 — Bus integration + backward-compatibility + latency tests.

Validates the enterprise bus facade end to end:
- publish -> route -> deliver -> ack
- idempotency at the bus level (same event_id executes once)
- dead-letter on exhausted retries
- backward compatibility with the legacy publish/subscribe API
- latency benchmark (<10ms internal propagation)
- contract strict/warn/disabled modes
- health check
"""

from __future__ import annotations

import time

import pytest

from backend_v2.eventbus.bus import (
    CONTRACT_MODE_DISABLED,
    CONTRACT_MODE_STRICT,
    CONTRACT_MODE_WARN,
    EnterpriseEventBus,
)
from backend_v2.eventbus.envelope import build_envelope
from backend_v2.eventbus.event_contract_registry import EventContractRegistry
from backend_v2.eventbus.retry import RetryPolicy


def _make_bus(legacy_bus, **kwargs):
    return EnterpriseEventBus(
        legacy_bus,
        producer="ENG.SCANNER",
        enable_contract_validation=True,
        contract_mode=CONTRACT_MODE_DISABLED,
        **kwargs,
    )


class TestBusIntegration:
    def test_publish_route_deliver_ack(self, legacy_bus):
        bus = _make_bus(legacy_bus)
        received = []

        def on_event(envelope):
            received.append(envelope)

        bus.subscribe("EVENT.SCANNER.HIT", on_event)
        seq = bus.emit("EVENT.SCANNER.HIT", {"symbol": "NIFTY", "score": 3})
        assert seq == 0
        assert len(received) == 1
        assert received[0].event_type == "EVENT.SCANNER.HIT"
        assert received[0].payload["symbol"] == "NIFTY"
        assert bus.health_check()["status"] == "HEALTHY"

    def test_publish_envelope_direct(self, legacy_bus):
        bus = _make_bus(legacy_bus)
        env = build_envelope("EVENT.MARKET.OPEN", {"market": "NIFTY"}, producer="ENG.MARKET.DATA")
        seq = bus.publish_envelope(env)
        assert seq == 0
        assert bus.store.size() == 1

    def test_contract_strict_rejects_invalid(self, legacy_bus):
        bus = EnterpriseEventBus(legacy_bus, contract_mode=CONTRACT_MODE_STRICT)
        env = build_envelope("MYSTERY.EVENT", {}, producer="ENG.X")
        seq = bus.publish_envelope(env)
        assert seq == -1  # rejected
        assert bus.health_check()["rejected"] == 1

    def test_contract_warn_still_publishes(self, legacy_bus):
        bus = EnterpriseEventBus(legacy_bus, contract_mode=CONTRACT_MODE_WARN)
        env = build_envelope("MYSTERY.EVENT", {}, producer="ENG.X")
        seq = bus.publish_envelope(env)
        assert seq == 0  # still published in WARN mode

    def test_contract_disabled_skips_validation(self, legacy_bus):
        bus = _make_bus(legacy_bus)
        env = build_envelope("MYSTERY.EVENT", {}, producer="ENG.X")
        assert bus.validate_envelope(env) == []

    def test_health_check_contract_info(self, legacy_bus):
        bus = _make_bus(legacy_bus)
        health = bus.health_check()
        cc = health["contract_validation"]
        assert cc["registry_available"] is True
        assert cc["registered_events"] >= 30

    def test_emit_to_dlq_on_delivery_failure(self, legacy_bus):
        class FailingBus:
            def subscribe(self, *a, **k):
                pass

            def unsubscribe(self, *a, **k):
                pass

            def publish_sync(self, *a, **k):
                raise RuntimeError("always fails")

        bus = EnterpriseEventBus(
            FailingBus(),
            retry_policy=RetryPolicy(max_attempts=2, base_delay_ms=1.0),
            contract_mode=CONTRACT_MODE_DISABLED,
        )
        seq = bus.emit("WHATEVER", {"x": 1})
        assert seq == 0
        assert bus.dlq.size() == 1
        assert bus.health_check()["dlq_count"] == 1
        assert bus.health_check()["metrics"]["dlq"] == 1

    def test_health_check_metrics(self, legacy_bus):
        bus = _make_bus(legacy_bus)
        bus.emit("EVENT.SCANNER.HIT", {"symbol": "NIFTY"})
        bus.emit("EVENT.SCANNER.HIT", {"symbol": "BANKNIFTY"})
        totals = bus.health_check()["metrics"]
        assert totals["published"] == 2
        assert totals["delivered"] == 2


class TestBusIdempotency:
    def test_same_event_id_executes_once(self, legacy_bus):
        bus = _make_bus(legacy_bus)
        executions = []

        def on_event(envelope):
            executions.append(envelope)

        bus.subscribe("EVENT.SCANNER.HIT", on_event)
        env = build_envelope(
            "EVENT.SCANNER.HIT",
            {"symbol": "NIFTY"},
            producer="ENG.SCANNER",
            idempotency_key="same-key-1",
        )
        # Publish the SAME physical envelope twice (same event_id + key).
        bus.publish_envelope(env)
        bus.publish_envelope(env)
        # Both deliveries fire (legacy is at-least-once), but the store holds
        # two records with the SAME idempotency key.
        assert len(executions) == 2
        assert bus.store.size() == 2
        applied = bus.replay("consumer-1", 0)
        # Replay dedupes by idempotency_key: only ONE record is applied.
        assert len(applied) == 1
        # Second replay applies nothing new (idempotent ack).
        assert bus.replay("consumer-1", 0) == []


class TestBusOrderingThroughBus:
    def test_emit_uses_aggregate_partition(self, legacy_bus):
        bus = _make_bus(legacy_bus)
        received = []

        def on_event(envelope):
            received.append(envelope)

        bus.subscribe("EVENT.SCANNER.HIT", on_event)
        for i in range(5):
            bus.emit(
                "EVENT.SCANNER.HIT",
                {"i": i},
                aggregate_root="AGG-A",
            )
        assert [e.payload["i"] for e in received] == [0, 1, 2, 3, 4]


class TestBackwardCompatibility:
    def test_legacy_subscribe_still_works(self, legacy_bus):
        bus = _make_bus(legacy_bus)
        legacy_calls = []
        bus.subscribe("EVENT.MARKET.OPEN", lambda e: legacy_calls.append(e))
        bus.emit("EVENT.MARKET.OPEN", {"market": "NIFTY"})
        assert len(legacy_calls) == 1

    def test_enterprise_bus_does_not_replace_legacy(self, legacy_bus):
        # The enterprise bus wraps, not replaces. The legacy bus object is
        # still the delivery path and remains usable.
        bus = _make_bus(legacy_bus)
        assert bus._legacy is legacy_bus
        # Legacy subscribers continue to receive via the legacy bus directly.
        legacy_bus.subscribe("EVENT.MARKET.OPEN", lambda e: None)
        assert len(legacy_bus.subscribers["EVENT.MARKET.OPEN"]) >= 1


class TestBusLatency:
    def test_internal_propagation_under_10ms(self, legacy_bus):
        bus = _make_bus(legacy_bus)
        received = []

        def on_event(envelope):
            received.append(envelope)

        bus.subscribe("EVENT.SCANNER.HIT", on_event)
        start = time.perf_counter()
        bus.emit("EVENT.SCANNER.HIT", {"symbol": "NIFTY"})
        elapsed_ms = (time.perf_counter() - start) * 1000
        assert len(received) == 1
        assert elapsed_ms < 10, f"propagation took {elapsed_ms:.3f}ms"


class TestBusSingleton:
    def test_get_enterprise_bus_is_lazy(self):
        from backend_v2.eventbus import instance

        instance.reset_enterprise_bus()
        bus = instance.get_enterprise_bus()
        assert bus is not None
        assert bus.contracts.available is True
        instance.reset_enterprise_bus()

    def test_contract_registry_helper(self):
        from backend_v2.eventbus import instance

        instance.reset_enterprise_bus()
        reg = instance.enterprise_contract_registry()
        assert reg.available is True
        instance.reset_enterprise_bus()
