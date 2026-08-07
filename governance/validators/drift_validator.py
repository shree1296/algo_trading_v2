"""Drift validator — (Phase 5) code vs registry drift detection.

Phase 0 — stdlib-only STUB. The full code-vs-registry drift detection is
activated in Phase 5 and requires runtime extraction. In Phase 0 this validator
degrades to an INFO note so the CI gate does not consume a non-existent path.
"""

from __future__ import annotations

from typing import List

from .models import Finding, RegistryDoc, ValidationReport


def validate_drift(docs: List[RegistryDoc], report: ValidationReport) -> None:
    report.add(Finding(
        severity="INFO",
        rule="DRIFT",
        message=("Drift detection is a Phase 5 concern. "
                 "Stub active in Phase 0 — no runtime code is inspected."),
    ))
