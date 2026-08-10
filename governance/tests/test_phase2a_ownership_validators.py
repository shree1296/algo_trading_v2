"""Phase 2A.1 — ownership validators enforce single-source-of-truth.

These tests protect the already-proven Phase 2A architecture ownership:
  - EV        -> ENG.CAPITAL (Layer 19 EVEngine.compute_ev)  [EV-001/002/003]
  - Capital   -> ENG.CAPITAL (Layer 19 capital pipeline)      [CAP-001/002/003]

Validators are stdlib-only static-inspection guards (no runtime imports). They
read governance machine JSON for ownership and scan repository source files as
raw text. These tests assert the validators report zero ERROR/CRITICAL on the
current clean tree and that the canonical single-owner implementations remain
intact.
"""

from __future__ import annotations

import os

from governance.validators.models import ValidationReport
from governance.validators import (
    capital_ownership_validator,
    ev_ownership_validator,
)

_REPO_ROOT = os.path.dirname(os.path.dirname(
    os.path.dirname(os.path.abspath(__file__))))


def _severity_mask(report: ValidationReport, *severities: str) -> list:
    return [f for f in report.findings if f.severity in severities]


def test_ev_ownership_validator_no_errors(machine_registries):
    """EV ownership validator must report no ERROR/CRITICAL on the clean tree."""
    report = ValidationReport()
    ev_ownership_validator.validate_ev_ownership(machine_registries, report)
    errors = _severity_mask(report, "ERROR", "CRITICAL")
    assert not errors, "\n".join(f"{f.severity} {f.rule}: {f.message}" for f in errors)


def test_capital_ownership_validator_no_errors(machine_registries):
    """Capital ownership validator must report no ERROR/CRITICAL on the clean tree."""
    report = ValidationReport()
    capital_ownership_validator.validate_capital_ownership(machine_registries, report)
    errors = _severity_mask(report, "ERROR", "CRITICAL")
    assert not errors, "\n".join(f"{f.severity} {f.rule}: {f.message}" for f in errors)


def test_canonical_ev_engine_present():
    """The single-owner EV implementation (EVEngine.compute_ev) must exist."""
    ev_engine_path = os.path.join(
        _REPO_ROOT, "backend_v2", "layer19_capital", "ev_engine.py")
    assert os.path.exists(ev_engine_path), f"Missing {ev_engine_path}"
    with open(ev_engine_path, "r", encoding="utf-8") as fh:
        src = fh.read()
    assert "def compute_ev" in src, "EVEngine.compute_ev missing — EV ownership broken"


def test_canonical_capital_pipeline_present():
    """The single-owner capital pipeline (Layer 19) must remain intact."""
    l19_dir = os.path.join(_REPO_ROOT, "backend_v2", "layer19_capital")
    for fname in ("capital_competition.py", "position_sizer.py"):
        path = os.path.join(l19_dir, fname)
        assert os.path.exists(path), f"Missing canonical capital owner: {path}"


def test_ev_ownership_maps_to_eng_capital(machine_registries):
    """The canonical EV field (expectedValue) must resolve to ENG.CAPITAL.

    ``ev`` / ``expected_value`` are runtime aliases of the canonical registered
    field ``expectedValue`` (see ev_ownership_validator EV-001). Only the
    canonical field is declared in the ownership registries.
    """
    owners = {}
    for doc in machine_registries:
        if doc.name not in ("canonical_data_dictionary", "state_ownership_matrix"):
            continue
        for entry in doc.entries:
            if not isinstance(entry, dict):
                continue
            field = entry.get("field")
            owner = entry.get("owner") or entry.get("write_owner")
            if isinstance(field, str) and isinstance(owner, str):
                owners.setdefault(field, owner)
    assert owners.get("expectedValue") == "ENG.CAPITAL", (
        f"Canonical EV field 'expectedValue' ownership is "
        f"'{owners.get('expectedValue')}', expected ENG.CAPITAL")


def test_capital_ownership_maps_to_eng_capital(machine_registries):
    """capitalRequired/qty/positionSize ownership must resolve to ENG.CAPITAL."""
    owners = {}
    for doc in machine_registries:
        if doc.name not in ("canonical_data_dictionary", "state_ownership_matrix"):
            continue
        for entry in doc.entries:
            if not isinstance(entry, dict):
                continue
            field = entry.get("field")
            owner = entry.get("owner") or entry.get("write_owner")
            if isinstance(field, str) and isinstance(owner, str):
                owners.setdefault(field, owner)
    for field in ("capitalRequired", "qty", "positionSize"):
        assert owners.get(field) == "ENG.CAPITAL", (
            f"Capital field '{field}' ownership is '{owners.get(field)}', expected ENG.CAPITAL")
