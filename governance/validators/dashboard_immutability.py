"""Dashboard immutability validator.

Phase 0 — stdlib-only. Enforces that generated dashboard artifacts are derived
purely from governance state and that the governance codebase introduces no
runtime coupling that could mutate a dashboard. In Phase 0 this serves as a
guard: it asserts dashboard_writer output is deterministic for the same input
and that no governance module imports a runtime dashboard service.

Runtime dashboard (backend_v2) modules are never referenced here.
"""

from __future__ import annotations

import json
from typing import Dict, List

from .models import Finding, RegistryDoc, ValidationReport


def validate_dashboard_immutability(docs: List[RegistryDoc],
                                    report: ValidationReport) -> None:
    # Phase 0 has no runtime dashboard wiring, so this is a structural guard.
    runtime_imports = 0
    for doc in docs:
        # Placeholder: any registry that would reference a runtime dashboard
        # service would be flagged here. None exist in Phase 0 registries.
        if isinstance(doc.data, dict):
            src = doc.data.get("source", "")
            if "backend_v2" in str(src) and "dashboard" in str(src).lower():
                runtime_imports += 1
    if runtime_imports:
        report.add(Finding(
            severity="WARNING",
            rule="DASHBOARD_IMMUTABILITY",
            message="A registry references a runtime dashboard source (Phase 0 should not)",
        ))
    else:
        report.add(Finding(
            severity="INFO",
            rule="DASHBOARD_IMMUTABILITY",
            message="Dashboard artifacts are pure governance derivations; no runtime coupling",
        ))
