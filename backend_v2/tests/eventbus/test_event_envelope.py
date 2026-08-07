"""Phase 1 — Event Envelope contract tests.

Validates the versioned envelope: identity, lineage, versioning, idempotency,
serialization round-trip, and immutability.
"""

from __future__ import annotations

import uuid

import pytest

from backend_v2.eventbus.envelope import EventEnvelope, build_envelope


class TestEventEnvelopeContract:
    def test_envelope_has_all_contract_fields(self):
        env = build_envelope(
            "EVENT.MARKET.OPEN",
            {"market": "NIFTY", "timestamp": 123},
            producer="ENG.MARKET.DATA",
        )
        assert env.event_type == "EVENT.MARKET.OPEN"
        assert env.event_version == "1.0.0"
        assert env.schema_version == "1"
        assert env.event_id
        assert env.idempotency_key
        assert env.producer == "ENG.MARKET.DATA"
        assert env.event_time > 0
        assert env.payload == {"market": "NIFTY", "timestamp": 123}

    def test_envelope_is_immutable(self):
        env = build_envelope("EVENT.MARKET.OPEN", {}, producer="ENG.MARKET.DATA")
        with pytest.raises(Exception):
            env.producer = "OTHER"  # frozen dataclass

    def test_idempotency_key_auto_generated_when_missing(self):
        env = build_envelope("EVENT.MARKET.OPEN", {}, producer="ENG.MARKET.DATA")
        assert env.idempotency_key == f"ENG.MARKET.DATA:EVENT.MARKET.OPEN:{env.event_id}"

    def test_custom_idempotency_key_preserved(self):
        env = build_envelope(
            "EVENT.MARKET.OPEN", {}, producer="ENG.MARKET.DATA", idempotency_key="k-1"
        )
        assert env.idempotency_key == "k-1"

    def test_lineage_fields(self):
        cause = build_envelope("EVENT.SCANNER.HIT", {}, producer="ENG.SCANNER")
        env = build_envelope(
            "EVENT.OPPORTUNITY.EVALUATED",
            {},
            producer="ENG.BRAIN.AI",
            correlation_id="corr-1",
            causation_id=cause.event_id,
        )
        assert env.correlation_id == "corr-1"
        assert env.causation_id == cause.event_id

    def test_to_dict_round_trip(self):
        env = build_envelope(
            "EVENT.MARKET.OPEN",
            {"market": "NIFTY"},
            producer="ENG.MARKET.DATA",
            idempotency_key="k-rt",
        )
        data = env.to_dict()
        assert data["event_type"] == "EVENT.MARKET.OPEN"
        assert data["idempotency_key"] == "k-rt"
        restored = EventEnvelope.from_dict(data)
        assert restored.to_dict() == data

    def test_event_ids_unique(self):
        ids = {build_envelope("EVENT.MARKET.OPEN", {}, producer="ENG.MARKET.DATA").event_id for _ in range(100)}
        assert len(ids) == 100

    def test_processing_time_none_until_set(self):
        env = build_envelope("EVENT.MARKET.OPEN", {}, producer="ENG.MARKET.DATA")
        assert env.processing_time is None
