"""Test: no broken namespaced cross-references."""

from __future__ import annotations

from governance.validators import reference_resolver
from governance.validators.models import ValidationReport


def test_all_references_resolve(machine_registries):
    """Reference resolver reports no ERROR findings."""
    report = ValidationReport()
    reference_resolver.validate_references(machine_registries, report)
    errors = [f for f in report.findings if f.severity in ("ERROR", "CRITICAL")]
    assert not errors, f"Broken references: {[f.message for f in errors]}"


def test_reference_resolver_detects_broken_ref():
    """A deliberately broken reference must be reported as ERROR."""
    from governance.validators.models import RegistryDoc

    doc = RegistryDoc(
        name="fixture",
        path="fixture.json",
        data={"registry": "FIXTURE", "version": "1.0.0", "records": []},
        entries=[{"id": "ENG.TEST", "depends_on": ["ENG.NOT.DEFINED"]}],
    )
    report = ValidationReport()
    reference_resolver.validate_references([doc], report)
    errors = [f for f in report.findings if f.severity == "ERROR"]
    assert errors, "Broken reference was not detected"

