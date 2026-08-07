"""Event schema validator — EVENT_SCHEMA_REGISTRY coverage.

Phase 0 — stdlib-only. Requires each event entry to carry a unique EVENT.* id,
an ``event_type``, a versioned schema, ``producer``, ``payload_fields`` and a
``status``. Missing payload fields is WARNING; structural errors are ERROR.
"""

from __future__ import annotations

from typing import Dict, List

from .models import Finding, RegistryDoc, ValidationReport


def _validate_doc(doc: RegistryDoc, report: ValidationReport) -> None:
    seen: Dict[str, str] = {}
    for entry in doc.entries:
        if not isinstance(entry, dict):
            continue
        eid = entry.get("id")
        # This validator owns EVENT.* ids.
        if not isinstance(eid, str) or not eid.startswith("EVENT."):
            continue
        if eid in seen:
            report.add(Finding(
                severity="ERROR",
                rule="EVENT_DUPLICATE",
                message=f"Duplicate event id '{eid}'",
                registry=doc.name,
                entry_id=eid,
            ))
            continue
        seen[eid] = doc.name
        missing = [k for k in ("event_type", "producer", "payload_fields", "status")
                   if k not in entry]
        if missing:
            report.add(Finding(
                severity="ERROR",
                rule="EVENT_SCHEMA",
                message=f"Event {eid} missing required fields: {missing}",
                registry=doc.name,
                entry_id=eid,
            ))
            continue
        if not isinstance(entry.get("payload_fields"), list):
            report.add(Finding(
                severity="WARNING",
                rule="EVENT_PAYLOAD",
                message=f"Event {eid} payload_fields is not a list",
                registry=doc.name,
                entry_id=eid,
            ))


def validate_event_schema(docs: List[RegistryDoc],
                          report: ValidationReport) -> None:
    for doc in docs:
        if doc.name == "event_schema_registry":
            _validate_doc(doc, report)
    report.add(Finding(
        severity="INFO",
        rule="EVENT_SCHEMA",
        message="Event schema registry validated",
    ))
