"""Enterprise Event Bus — event contract registry.

Phase 1: Reads the canonical ``EVENT_SCHEMA_REGISTRY`` (governance machine JSON)
and exposes contract validation for envelopes. This makes the event bus conform
to the governance-registered event schemas (versioned, with lineage).

Ownership: Event Schema Registry (architecture) owns the schemas; Event Bus
reads and enforces them. This module is stdlib-only (json) plus a path to the
governance machine registry. It does NOT import runtime business logic.

Backward compatible: if the registry is missing, validation is skipped (INFO)
so the bus remains operational; validation becomes authoritative once the
registry file is present.
"""

from __future__ import annotations

import json
import os
from typing import Any, Dict, List, Optional

# Governance machine registry (canonical source). Resolved relative to this file.
_GOVERNANCE_MACHINE = os.path.normpath(
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "governance", "machine")
)
_EVENT_SCHEMA_PATH = os.path.join(_GOVERNANCE_MACHINE, "event_schema_registry.json")


class EventContractRegistry:
    """Loads and queries the EVENT_SCHEMA_REGISTRY machine JSON."""

    def __init__(self, path: Optional[str] = None) -> None:
        self._path = path or _EVENT_SCHEMA_PATH
        self._schemas: Dict[str, Dict[str, Any]] = {}
        self._loaded = self._load()

    def _load(self) -> bool:
        if not os.path.exists(self._path):
            return False
        try:
            with open(self._path, "r", encoding="utf-8") as fh:
                data = json.load(fh)
        except (OSError, json.JSONDecodeError):
            return False
        for rec in data.get("records", []):
            if isinstance(rec, dict) and rec.get("id"):
                self._schemas[rec["id"]] = rec
        return True

    @property
    def available(self) -> bool:
        return self._loaded

    def schema(self, event_id: str) -> Optional[Dict[str, Any]]:
        return self._schemas.get(event_id)

    def event_type_for(self, event_id: str) -> Optional[str]:
        rec = self._schemas.get(event_id)
        return rec.get("event_type") if rec else None

    def validate_envelope(self, envelope: Any) -> List[str]:
        """Validate an envelope against the contract registry.

        Returns a list of violation messages (empty == valid). If the registry
        is unavailable, returns [] (validation skipped, non-blocking).
        """
        violations: List[str] = []
        if not self._loaded:
            return violations
        rec = self._schemas.get(envelope.event_type)
        if rec is None:
            # The envelope uses 'event_type' (e.g. MARKET_OPEN). Map by id.
            rec = self._find_by_event_type(envelope.event_type)
        if rec is None:
            violations.append(f"unregistered event type: {envelope.event_type}")
            return violations
        # Version check.
        required_version = rec.get("event_version", "1.0.0")
        if envelope.event_version != required_version:
            violations.append(
                f"event {envelope.event_type} version {envelope.event_version} "
                f"!= expected {required_version}"
            )
        # Payload field coverage (best-effort).
        payload_fields = rec.get("payload_fields", [])
        if payload_fields:
            missing = [f for f in payload_fields if f not in envelope.payload]
            if missing:
                violations.append(
                    f"event {envelope.event_type} missing payload fields: {missing}"
                )
        return violations

    def _find_by_event_type(self, event_type: str) -> Optional[Dict[str, Any]]:
        for rec in self._schemas.values():
            if rec.get("event_type") == event_type:
                return rec
        return None

    def registered_event_ids(self) -> List[str]:
        return list(self._schemas.keys())

    def snapshot(self) -> Dict[str, Any]:
        return {
            "available": self._loaded,
            "registry_path": self._path,
            "registered_events": len(self._schemas),
        }
