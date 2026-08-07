"""ID uniqueness validator — global namespaced ID uniqueness.

Phase 0 — stdlib-only. Collects every namespaced ID defined across all machine
registries and flags duplicates. Duplicate formula IDs are CRITICAL per the
Phase 0 spec; other duplicates are ERROR.

Derived registries (those that declare ``derived_from`` in their metadata header)
may legitimately reuse the source registry's IDs (e.g. STATE_OWNERSHIP_MATRIX
reuses FIELD.* IDs from CANONICAL_DATA_DICTIONARY). Such reuse is INFO.
"""

from __future__ import annotations

from typing import Dict, List

from .models import Finding, RegistryDoc, ValidationReport


def validate_id_uniqueness(docs: List[RegistryDoc], report: ValidationReport) -> None:
    # Map each registry name to its canonical registry kind (from metadata header).
    kind_by_name: Dict[str, str] = {}
    for doc in docs:
        if isinstance(doc.data, dict):
            kind_by_name[doc.name] = doc.data.get("registry", "")

    # seen: id -> registry name that first defined it.
    seen: Dict[str, str] = {}
    dupes = False
    for doc in docs:
        derived_from = None
        if isinstance(doc.data, dict):
            derived_from = doc.data.get("derived_from")
        for entry in doc.entries:
            if not isinstance(entry, dict):
                continue
            eid = entry.get("id")
            if not isinstance(eid, str) or not eid:
                continue
            if eid in seen:
                dupes = True
                # A derived registry may legitimately re-declare the source
                # registry's IDs (e.g. STATE_OWNERSHIP_MATRIX -> CANONICAL_DATA_DICTIONARY).
                source_kind = kind_by_name.get(seen[eid], "")
                if derived_from and source_kind == derived_from:
                    report.add(Finding(
                        severity="INFO",
                        rule="ID_UNIQUENESS",
                        message=f"Derived registry {doc.name} reuses source ID '{eid}' (allowed)",
                        registry=doc.name,
                        entry_id=eid,
                    ))
                    continue
                severity = "CRITICAL" if eid.startswith("FORMULA.") else "ERROR"
                report.add(Finding(
                    severity=severity,
                    rule="ID_UNIQUENESS",
                    message=f"Duplicate namespaced ID '{eid}' in {seen[eid]} and {doc.name}",
                    registry=doc.name,
                    entry_id=eid,
                ))
            else:
                seen[eid] = doc.name
    if not dupes:
        report.add(Finding(
            severity="INFO",
            rule="ID_UNIQUENESS",
            message="No duplicate namespaced IDs across registries",
        ))

