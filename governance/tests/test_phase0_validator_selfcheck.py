"""Test: validators validate the seed fixtures and machine registries cleanly."""

from __future__ import annotations

import os

from governance.validators.models import ValidationReport
from governance.validators import (
    api_contract_validator,
    capital_ownership_validator,
    decision_ownership_validator,
    decision_trace_validator,
    decision_validator,
    dependency_validator,
    engine_contract_validator,
    ev_ownership_validator,
    event_schema_validator,
    formula_validator,
    ownership_validator,
    projection_validator,
)


def test_all_coverage_validators_pass(machine_registries):
    """All coverage validators must report zero ERROR/CRITICAL on the registries."""
    report = ValidationReport()
    for validator in (
        api_contract_validator.validate_api_contract,
        capital_ownership_validator.validate_capital_ownership,
        decision_ownership_validator.validate_decision_ownership,
        decision_trace_validator.validate_decision_trace,
        decision_validator.validate_decision,
        dependency_validator.validate_dependency,
        engine_contract_validator.validate_engine_contract,
        ev_ownership_validator.validate_ev_ownership,
        event_schema_validator.validate_event_schema,
        formula_validator.validate_formula,
        ownership_validator.validate_ownership,
        projection_validator.validate_projection,
    ):
        validator(machine_registries, report)
    errors = [f for f in report.findings if f.severity in ("ERROR", "CRITICAL")]
    assert not errors, "\n".join(f"{f.severity} {f.rule}: {f.message}" for f in errors)


def test_fixtures_are_valid_json(governance_fixtures):
    """All 9 seed fixtures parse and carry the six extraction metadata fields."""
    required = {"generated_at", "git_commit", "branch", "python_version",
                "extractor_version", "source_paths"}
    for name, data in governance_fixtures.items():
        missing = required - set(data.keys())
        assert not missing, f"{name} missing metadata: {missing}"
        assert isinstance(data.get("records"), list), f"{name} records must be a list"


def test_runner_exits_zero_on_clean_tree():
    """The governance runner must exit 0 on the clean Phase 0 tree."""
    import subprocess
    import sys

    project_root = os.path.dirname(os.path.dirname(
        os.path.dirname(os.path.abspath(__file__))))
    # Invoke as a module; the runner package uses relative imports.
    result = subprocess.run(
        [sys.executable, "-m", "governance.validators.governance_runner"],
        cwd=project_root,
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, (
        f"governance_runner exited {result.returncode}\n"
        f"stdout: {result.stdout}\nstderr: {result.stderr}"
    )
