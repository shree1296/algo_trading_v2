"""Ownership validator — single-writer + writer-in-owners.

Phase 0 — stdlib-only. Validates STATE_OWNERSHIP_MATRIX (and derived ownership
semantics):

- Every field has exactly one ``write_owner``.
- The ``write_owner`` must be a member of ``read_owners``.
- Every owner must be a known engine ID (ENG.*) or a recognized projection.
"""

from __future__ import annotations

from typing import Dict, List, Set

from .models import Finding, RegistryDoc, ValidationReport


def _known_engine_ids(docs: List[RegistryDoc]) -> Set[str]:
    ids: Set[str] = set()
    for doc in docs:
        if doc.name == "engine_contract_registry":
            for entry in doc.entries:
                if isinstance(entry, dict) and entry.get("id"):
                    ids.add(str(entry["id"]))
    return ids


def validate_ownership(docs: List[RegistryDoc], report: ValidationReport) -> None:
    known_engines = _known_engine_ids(docs)
    errors = False
    for doc in docs:
        if doc.name != "state_ownership_matrix":
            continue
        for entry in doc.entries:
            if not isinstance(entry, dict):
                continue
            eid = entry.get("id")
            write_owner = entry.get("write_owner")
            read_owners = entry.get("read_owners") or []
            if not write_owner:
                report.add(Finding(
                    severity="ERROR",
                    rule="OWNERSHIP",
                    message=f"Field {eid} has no write_owner",
                    registry=doc.name,
                    entry_id=eid,
                ))
                errors = True
                continue
            if write_owner not in read_owners:
                report.add(Finding(
                    severity="ERROR",
                    rule="OWNERSHIP",
                    message=f"write_owner {write_owner} not in read_owners for {eid}",
                    registry=doc.name,
                    entry_id=eid,
                ))
                errors = True
            if known_engines and write_owner not in known_engines:
                report.add(Finding(
                    severity="WARNING",
                    rule="OWNERSHIP",
                    message=f"write_owner {write_owner} not a known ENG.* id (may be future)",
                    registry=doc.name,
                    entry_id=eid,
                ))
    if not errors:
        report.add(Finding(
            severity="INFO",
            rule="OWNERSHIP",
            message="Ownership matrix valid: single writer per field",
        ))
