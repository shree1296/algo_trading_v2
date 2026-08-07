"""API contract validator — API_CONTRACT_REGISTRY coverage.

Phase 0 — stdlib-only. Requires each API entry to have a unique API.* id,
``path``, ``method``, ``owner``, ``consumer`` and ``version``. Missing
latency_sla is WARNING.
"""

from __future__ import annotations

from typing import Dict, List

from .models import Finding, RegistryDoc, ValidationReport


def validate_api_contract(docs: List[RegistryDoc], report: ValidationReport) -> None:
    seen: Dict[str, str] = {}
    for doc in docs:
        if doc.name != "api_contract_registry":
            continue
        for entry in doc.entries:
            if not isinstance(entry, dict):
                continue
            eid = entry.get("id")
            if not isinstance(eid, str) or not eid.startswith("API."):
                continue
            if eid in seen:
                report.add(Finding(
                    severity="ERROR",
                    rule="API_DUPLICATE",
                    message=f"Duplicate API id '{eid}'",
                    registry=doc.name,
                    entry_id=eid,
                ))
                continue
            seen[eid] = doc.name
            missing = [k for k in ("path", "method", "owner", "consumer", "version")
                       if k not in entry]
            if missing:
                report.add(Finding(
                    severity="ERROR",
                    rule="API_SCHEMA",
                    message=f"API {eid} missing required fields: {missing}",
                    registry=doc.name,
                    entry_id=eid,
                ))
            if "latency_sla" not in entry:
                report.add(Finding(
                    severity="WARNING",
                    rule="API_SLA",
                    message=f"API {eid} has no latency_sla declared",
                    registry=doc.name,
                    entry_id=eid,
                ))
    report.add(Finding(
        severity="INFO",
        rule="API_CONTRACT",
        message="API contract registry validated",
    ))
