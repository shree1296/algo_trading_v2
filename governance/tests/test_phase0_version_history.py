"""Test: version lineages valid + registry dependency versions satisfied."""

from __future__ import annotations

from governance.validators import version_validator
from governance.validators.models import RegistryDoc, ValidationReport


def test_version_lineages_and_ranges(machine_registries):
    """Version validator reports no ERROR/CRITICAL findings."""
    report = ValidationReport()
    version_validator.validate_version(machine_registries, report)
    errors = [f for f in report.findings if f.severity in ("ERROR", "CRITICAL")]
    assert not errors, f"Version errors: {[f.message for f in errors]}"


def test_version_validator_detects_broken_lineage():
    """A lineage with a mismatched previous_version must be detected."""
    doc = RegistryDoc(
        name="fixture",
        path="fixture.json",
        data={"registry": "FIXTURE", "version": "1.0.0"},
        entries=[{
            "id": "EVENT.TEST",
            "version_lineage": [
                {"version": "1.0.0", "effective_from": "2024-01-01",
                 "effective_until": None, "previous_version": "9.9.9",
                 "supersedes": [], "breaking_change": False},
            ],
        }],
    )
    report = ValidationReport()
    version_validator.validate_version([doc], report)
    errors = [f for f in report.findings if f.severity == "ERROR"]
    assert errors, "Broken lineage was not detected"

