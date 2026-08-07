"""Reference resolver — validates namespaced cross-references.

Phase 0 — stdlib-only. Collects every namespaced ID defined across all machine
registries, then validates that every cross-reference (a string value that looks
like a namespaced ID) resolves to a known ID. Broken references are ERROR.

Externally-managed namespaces (e.g. ``EXPLAIN.*``, owned by a later phase) are
validated by pattern only and reported as INFO.
"""

from __future__ import annotations

import re
from typing import Any, Dict, List

from .models import Finding, RegistryDoc, ValidationReport

# Namespaces owned by later phases (not Phase 0 registries). References to these
# are pattern-validated only until their owning phase registers them.
_EXTERNAL_NAMESPACES = ("EXPLAIN",)

_ID_RE = re.compile(
    r"^(?:FIELD|EVENT|ENG|ENTITY|STORE|DECISION|FEATURE|STRATEGY|"
    r"FORMULA|PROJECTION|API|ADR|EXPLAIN)\.[A-Z0-9_.]+$"
)


def _collect_all_ids(docs: List[RegistryDoc]) -> Dict[str, str]:
    """Map every known namespaced ID to its originating registry name."""
    ids: Dict[str, str] = {}
    for doc in docs:
        for entry in doc.entries:
            if isinstance(entry, dict):
                eid = entry.get("id")
                if isinstance(eid, str) and eid:
                    ids.setdefault(eid, doc.name)
    return ids


def _iter_reference_values(entry: Dict[str, Any]):
    """Yield string values that look like namespaced cross-references."""
    for key, value in entry.items():
        if key == "id":
            continue
        if isinstance(value, str):
            if _ID_RE.match(value):
                yield value
        elif isinstance(value, list):
            for item in value:
                if isinstance(item, str) and _ID_RE.match(item):
                    yield item


def validate_references(docs: List[RegistryDoc], report: ValidationReport) -> None:
    """Validate that every namespaced cross-reference resolves to a known ID."""
    known = _collect_all_ids(docs)
    broken: List[str] = []
    for doc in docs:
        for entry in doc.entries:
            if not isinstance(entry, dict):
                continue
            eid = entry.get("id")
            for ref in _iter_reference_values(entry):
                if ref in known:
                    continue
                namespace = ref.split(".", 1)[0]
                if namespace in _EXTERNAL_NAMESPACES:
                    report.add(Finding(
                        severity="INFO",
                        rule="REFERENCE_RESOLUTION",
                        message=f"External reference '{ref}' (owned by a later phase)",
                        registry=doc.name,
                        entry_id=eid,
                    ))
                    continue
                report.add(Finding(
                    severity="ERROR",
                    rule="REFERENCE_RESOLUTION",
                    message=f"Broken reference '{ref}' in {doc.name}",
                    registry=doc.name,
                    entry_id=eid,
                ))
                broken.append(ref)
    if not broken:
        report.add(Finding(
            severity="INFO",
            rule="REFERENCE_RESOLUTION",
            message="All namespaced references resolve",
        ))

