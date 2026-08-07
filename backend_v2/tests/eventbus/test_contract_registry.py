"""Phase 1 — Event Contract Registry tests.

Validates that the bus conforms to the governance EVENT_SCHEMA_REGISTRY:
event IDs map to event types, version check, payload field coverage, and
registry availability.
"""

from __future__ import annotations

import pytest

from backend_v2.eventbus.envelope import build_envelope
from backend_v2.eventbus.event_contract_registry import EventContractRegistry


@pytest.fixture
def registry():
    return EventContractRegistry()


class TestEventContractRegistry:
    def test_registry_available(self, registry):
        assert registry.available is True

    def test_loads_registered_events(self, registry):
        assert len(registry.registered_event_ids()) >= 30

    def test_event_type_mapping(self, registry):
        assert registry.event_type_for("EVENT.MARKET.OPEN") == "MARKET_OPEN"
        assert registry.event_type_for("EVENT.SCANNER.CANDIDATES") == "CANDIDATES_UPDATED_EVENT"

    def test_valid_envelope_passes(self, registry):
        env = build_envelope(
            "EVENT.MARKET.OPEN",
            {"market": "NIFTY", "timestamp": 1},
            producer="ENG.MARKET.DATA",
        )
        assert registry.validate_envelope(env) == []

    def test_valid_envelope_by_event_type(self, registry):
        # Envelope uses legacy event_type (MARKET_OPEN) not ID.
        env = build_envelope(
            "MARKET_OPEN",
            {"market": "NIFTY", "timestamp": 1},
            producer="ENG.MARKET.DATA",
        )
        assert registry.validate_envelope(env) == []

    def test_unregistered_event_type_violation(self, registry):
        env = build_envelope(
            "MYSTERY.EVENT",
            {},
            producer="ENG.UNKNOWN",
        )
        violations = registry.validate_envelope(env)
        assert any("unregistered" in v for v in violations)

    def test_version_mismatch_violation(self, registry):
        env = build_envelope(
            "EVENT.MARKET.OPEN",
            {"market": "NIFTY", "timestamp": 1},
            producer="ENG.MARKET.DATA",
            event_version="9.9.9",
        )
        violations = registry.validate_envelope(env)
        assert any("version" in v for v in violations)

    def test_missing_payload_fields_violation(self, registry):
        # MARKET_OPEN requires ["market", "timestamp"].
        env = build_envelope(
            "EVENT.MARKET.OPEN",
            {"market": "NIFTY"},
            producer="ENG.MARKET.DATA",
        )
        violations = registry.validate_envelope(env)
        assert any("missing payload fields" in v for v in violations)

    def test_registry_missing_is_non_blocking(self, tmp_path):
        reg = EventContractRegistry(path=str(tmp_path / "nonexistent.json"))
        assert reg.available is False
        env = build_envelope("WHATEVER", {}, producer="ENG.X")
        assert reg.validate_envelope(env) == []  # skipped, bus stays operational
