"""Governance runner — orchestrates all validators; exit-code contract.

Phase 0 — stdlib-only. Renders registries, runs the validator pipeline in
deterministic order, writes reports + dashboard + fingerprint, and exits:

- 0 if no ERROR/CRITICAL
- 1 if any ERROR/CRITICAL
- 2 if the runner is misconfigured (e.g. missing registry_index)

run() returns the exit code; the module can be invoked from CI directly.
"""

from __future__ import annotations

import sys
from typing import List, Optional

from . import (api_contract_validator, capital_ownership_validator,
               dashboard_immutability, dashboard_writer,
               decision_ownership_validator, decision_trace_validator,
               decision_validator, dependency_validator, drift_validator,
               engine_contract_validator, event_schema_validator,
               ev_ownership_validator, fingerprint,
               formula_validator, id_uniqueness, markdown_renderer,
               no_runtime_leak, ownership_validator, projection_validator,
               reference_resolver, registry_loader, report_writer,
               version_validator)
from .models import Finding, RegistryDoc, ValidationReport


def _load_indexed_registries() -> Optional[List[RegistryDoc]]:
    """Load all registries listed in registry_index; None on misconfig."""
    index = registry_loader.load_registry("registry_index")
    if index is None:
        return None
    docs = registry_loader.load_all_registries("registry_index")
    if not docs:
        return None
    return docs


def run() -> int:
    """Run the full validation pipeline. Returns the process exit code (0/1/2)."""
    report = ValidationReport()

    # 0) No-runtime-leakage static scan (runs first; CRITICAL on leak).
    no_runtime_leak.scan_no_runtime_leak(report)

    docs = _load_indexed_registries()
    if docs is None:
        report.add(Finding(
            severity="CRITICAL",
            rule="RUNNER_MISCONFIG",
            message="registry_index.json missing or lists no registries",
        ))
        report_writer.write_report(report)
        return 2

    # 1) Registry integrity (implicit: every doc parses; metadata needed below).
    version_validator.validate_version(docs, report)
    # 2) ID uniqueness.
    id_uniqueness.validate_id_uniqueness(docs, report)
    # 3) Reference resolution.
    reference_resolver.validate_references(docs, report)
    # 4) Ownership.
    ownership_validator.validate_ownership(docs, report)
# 4a) EV + Capital ownership protection (Phase 2A.1).
    ev_ownership_validator.validate_ev_ownership(docs, report)
    capital_ownership_validator.validate_capital_ownership(docs, report)
    # 4b) Decision ownership + DecisionTrace integrity (Phase 2A.2).
    decision_ownership_validator.validate_decision_ownership(docs, report)
    decision_trace_validator.validate_decision_trace(docs, report)
    # 5) Formula.
    formula_validator.validate_formula(docs, report)
    # 6) Coverage validators.
    event_schema_validator.validate_event_schema(docs, report)
    decision_validator.validate_decision(docs, report)
    projection_validator.validate_projection(docs, report)
    api_contract_validator.validate_api_contract(docs, report)
    engine_contract_validator.validate_engine_contract(docs, report)
    dependency_validator.validate_dependency(docs, report)
    # 7) Drift (Phase 5 stub).
    drift_validator.validate_drift(docs, report)
    # 8) Dashboard immutability guard.
    dashboard_immutability.validate_dashboard_immutability(docs, report)

    # Render registries (docs) + write artifacts.
    markdown_renderer.render_all(docs)
    report_writer.write_report(report)
    dashboard_writer.write_dashboard(docs, report)
    fingerprint.write_fingerprint(docs)

    return 0 if not report.has_error() else 1


def main(argv: Optional[List[str]] = None) -> int:
    code = run()
    print(f"governance_runner exit code: {code}")
    return code


if __name__ == "__main__":
    sys.exit(main())
