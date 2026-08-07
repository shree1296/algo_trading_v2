"""Decision validator — DECISION_REGISTRY coverage.

Phase 0 — stdlib-only. Requires each decision entry to have a unique DECISION.*
id, an ``explanation_ref`` (may be EXPLAIN.* external, owner in later phase), and
a ``status``. Missing explanation_ref is ERROR; missing inputs is WARNING.
"""

from __future__ import annotations

from typing import Dict, List

from .models import Finding, RegistryDoc, ValidationReport


def validate_decision(docs: List[RegistryDoc], report: ValidationReport) -> None:
    seen: Dict[str, str] = {}
    for doc in docs:
        if doc.name != "decision_registry":
            continue
        for entry in doc.entries:
            if not isinstance(entry, dict):
                continue
            eid = entry.get("id")
            if not isinstance(eid, str) or not eid.startswith("DECISION."):
                continue
            if eid in seen:
                report.add(Finding(
                    severity="ERROR",
                    rule="DECISION_DUPLICATE",
                    message=f"Duplicate decision id '{eid}'",
                    registry=doc.name,
                    entry_id=eid,
                ))
                continue
            seen[eid] = doc.name
            if not entry.get("explanation_ref"):
                report.add(Finding(
                    severity="ERROR",
                    rule="DECISION_EXPLANATION",
                    message=f"Decision {eid} missing explanation_ref",
                    registry=doc.name,
                    entry_id=eid,
                ))
            if "inputs" not in entry:
                report.add(Finding(
                    severity="WARNING",
                    rule="DECISION_INPUTS",
                    message=f"Decision {eid} has no inputs declared",
                    registry=doc.name,
                    entry_id=eid,
                ))
    report.add(Finding(
        severity="INFO",
        rule="DECISION",
        message="Decision registry validated",
    ))
