"""Test: no duplicate namespaced IDs."""

from __future__ import annotations

from governance.validators import id_uniqueness
from governance.validators.models import RegistryDoc, ValidationReport


def test_no_duplicate_ids(machine_registries):
    """ID uniqueness validator reports no ERROR/CRITICAL findings."""
    report = ValidationReport()
    id_uniqueness.validate_id_uniqueness(machine_registries, report)
    errors = [f for f in report.findings if f.severity in ("ERROR", "CRITICAL")]
    assert not errors, f"Duplicate IDs: {[f.message for f in errors]}"


def test_id_uniqueness_detects_duplicate():
    """A deliberate duplicate ID must be detected."""
    doc = RegistryDoc(
        name="fixture",
        path="fixture.json",
        data={"registry": "FIXTURE", "version": "1.0.0"},
        entries=[{"id": "ENG.TEST"}, {"id": "ENG.TEST"}],
    )
    report = ValidationReport()
    id_uniqueness.validate_id_uniqueness([doc], report)
    errors = [f for f in report.findings if f.severity in ("ERROR", "CRITICAL")]
    assert errors, "Duplicate ID was not detected"

