"""Engine contract validator — ENGINE_CONTRACT_REGISTRY + plugin fields.

Phase 0 — stdlib-only. Requires each engine entry to have a unique ENG.* id,
an ``engine`` name, ``layer``, ``contract_version`` and a ``status``. Plugin
engines (``plugin: true``) may carry plugin metadata; external ``plugin_owner``
is allowed. Missing contract fields is WARNING.
"""

from __future__ import annotations

from typing import Dict, List

from .models import Finding, RegistryDoc, ValidationReport


def validate_engine_contract(docs: List[RegistryDoc],
                             report: ValidationReport) -> None:
    seen: Dict[str, str] = {}
    for doc in docs:
        if doc.name != "engine_contract_registry":
            continue
        for entry in doc.entries:
            if not isinstance(entry, dict):
                continue
            eid = entry.get("id")
            if not isinstance(eid, str) or not eid.startswith("ENG."):
                continue
            if eid in seen:
                report.add(Finding(
                    severity="ERROR",
                    rule="ENGINE_DUPLICATE",
                    message=f"Duplicate engine id '{eid}'",
                    registry=doc.name,
                    entry_id=eid,
                ))
                continue
            seen[eid] = doc.name
            missing = [k for k in ("engine", "layer", "contract_version", "status")
                       if k not in entry]
            if missing:
                report.add(Finding(
                    severity="ERROR",
                    rule="ENGINE_SCHEMA",
                    message=f"Engine {eid} missing required fields: {missing}",
                    registry=doc.name,
                    entry_id=eid,
                ))
            # Plugin future-proofing.
            if entry.get("plugin") is True:
                for k in ("plugin_owner", "plugin_version", "plugin_contract"):
                    if k not in entry:
                        report.add(Finding(
                            severity="WARNING",
                            rule="ENGINE_PLUGIN",
                            message=f"Plugin engine {eid} missing '{k}'",
                            registry=doc.name,
                            entry_id=eid,
                        ))
    report.add(Finding(
        severity="INFO",
        rule="ENGINE_CONTRACT",
        message="Engine contract registry validated",
    ))
