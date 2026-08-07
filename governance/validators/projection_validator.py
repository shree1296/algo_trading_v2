"""Projection validator — PROJECTION_REGISTRY coverage.

Phase 0 — stdlib-only. Requires each projection entry to have a unique
PROJECTION.* id, ``owner``, ``consumes`` (with version ranges) and ``produces``.
Missing replay_support is WARNING. Consuming an unsupported/unknown event version
is handled by the version validator for registry deps, and unknown event refs by
the reference resolver.
"""

from __future__ import annotations

from typing import Dict, List

from .models import Finding, RegistryDoc, ValidationReport


def validate_projection(docs: List[RegistryDoc], report: ValidationReport) -> None:
    seen: Dict[str, str] = {}
    for doc in docs:
        if doc.name != "projection_registry":
            continue
        for entry in doc.entries:
            if not isinstance(entry, dict):
                continue
            eid = entry.get("id")
            if not isinstance(eid, str) or not eid.startswith("PROJECTION."):
                continue
            if eid in seen:
                report.add(Finding(
                    severity="ERROR",
                    rule="PROJECTION_DUPLICATE",
                    message=f"Duplicate projection id '{eid}'",
                    registry=doc.name,
                    entry_id=eid,
                ))
                continue
            seen[eid] = doc.name
            missing = [k for k in ("owner", "consumes", "produces", "refresh_mode")
                       if k not in entry]
            if missing:
                report.add(Finding(
                    severity="ERROR",
                    rule="PROJECTION_SCHEMA",
                    message=f"Projection {eid} missing required fields: {missing}",
                    registry=doc.name,
                    entry_id=eid,
                ))
            if "replay_support" not in entry:
                report.add(Finding(
                    severity="WARNING",
                    rule="PROJECTION_REPLAY",
                    message=f"Projection {eid} has no replay_support declared",
                    registry=doc.name,
                    entry_id=eid,
                ))
    report.add(Finding(
        severity="INFO",
        rule="PROJECTION",
        message="Projection registry validated",
    ))
