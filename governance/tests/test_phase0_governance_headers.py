"""Test: required metadata headers present on every machine registry."""

from __future__ import annotations

from governance.validators.models import ValidationReport

_REQUIRED = ("registry", "version", "owner", "status", "schema_version", "history")


def test_required_metadata_present(machine_registries):
    """Each machine registry must carry the six required header fields."""
    problems = []
    for doc in machine_registries:
        data = doc.data or {}
        for key in _REQUIRED:
            if key not in data:
                problems.append(f"{doc.name}: missing '{key}'")
    assert not problems, "\n".join(problems)


def test_required_metadata_types(machine_registries):
    """registry/owner/status must be strings; version semver-shaped; history list."""
    problems = []
    for doc in machine_registries:
        data = doc.data or {}
        for key in ("registry", "owner", "status"):
            if not isinstance(data.get(key), str):
                problems.append(f"{doc.name}: '{key}' must be a string")
        version = data.get("version", "")
        if not isinstance(version, str) or len(version.split(".")) != 3:
            problems.append(f"{doc.name}: version '{version}' must be semver X.Y.Z")
        if not isinstance(data.get("history"), list):
            problems.append(f"{doc.name}: 'history' must be a list")
    assert not problems, "\n".join(problems)


def test_status_lifecycle_values(machine_registries):
    """status must be one of the fixed lifecycle values."""
    allowed = {"PROPOSED", "UNDER_REVIEW", "APPROVED", "ACTIVE", "DEPRECATED", "RETIRED"}
    problems = []
    for doc in machine_registries:
        status = (doc.data or {}).get("status")
        if status not in allowed:
            problems.append(f"{doc.name}: invalid status '{status}'")
    assert not problems, "\n".join(problems)


def test_dashboard_immutability_report(machine_registries):
    """Dashboard immutability validator must pass with INFO only."""
    from governance.validators import dashboard_immutability

    report = ValidationReport()
    dashboard_immutability.validate_dashboard_immutability(machine_registries, report)
    errors = [f for f in report.findings if f.severity in ("ERROR", "CRITICAL")]
    assert not errors, f"Dashboard immutability violations: {errors}"

