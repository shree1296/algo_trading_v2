"""Tests for CAP-003 live-wiring enforcement (Phase 2B.4 / STEP 9).

These prove the strengthened capital ownership validator machine-enforces the
CAP-003 invariant:

  Layer 8 / legacy capital components (Layer 8 ``capital_manager`` /
  ``position_sizer``, ``capital_orchestrator``, ``RiskRuntime``) must NOT be
  LIVE-WIRED / REGISTERED / EFFECTIVE production capital owners. Layer 19
  (ENG.CAPITAL) is the SOLE capital owner.

Scope boundary:
  - Merely having a deprecated legacy file in-tree is NOT a violation.
  - Docs/comments/tests mentioning layer8 capital are NOT violations.
  - Tests / patches / qa / scripts / tools are excluded from the scan.
  - CAP-003 fails ONLY when a production module live-wires / registers /
    constructs one of these as a capital authority.

The tests inject a synthetic set of source files via monkeypatch (never
touching the repository) — the same pattern used by the Phase 2A.2 decision
validator tests.
"""
from __future__ import annotations

import os

import pytest

from governance.validators.models import ValidationReport
from governance.validators import capital_ownership_validator

_REPO_ROOT = os.path.dirname(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def _run_scan(files: dict, monkeypatch) -> ValidationReport:
    """Run CAP-003 scan with a synthetic file set.

    ``files`` maps a repo-relative path -> file source text. We monkeypatch
    ``_iter_repo_source_files`` to return the synthetic absolute paths and
    ``_read_optional`` to return the injected content.
    """
    abs_files = [os.path.join(_REPO_ROOT, rel) for rel in files]

    monkeypatch.setattr(
        capital_ownership_validator,
        "_iter_repo_source_files",
        lambda: abs_files,
    )
    monkeypatch.setattr(
        capital_ownership_validator,
        "_read_optional",
        lambda p: files.get(os.path.relpath(p, _REPO_ROOT).replace("\\", "/"), ""),
    )

    report = ValidationReport()
    capital_ownership_validator._scan_cap003(report)
    return report


def _rules(report: ValidationReport) -> list:
    return [f.rule for f in report.findings]


# --------------------------------------------------------------------------- #
# 1. Current clean tree -> PASS (no live Layer 8/legacy capital authority)
# --------------------------------------------------------------------------- #
def test_cap003_passes_on_clean_tree():
    """The real repository CAP-003 scan reports no ERROR on the clean tree."""
    report = ValidationReport()
    capital_ownership_validator._scan_cap003(report)
    errors = [f for f in report.findings if f.severity in ("ERROR", "CRITICAL")]
    assert not errors, "\n".join(f"{f.severity} {f.rule}: {f.message}" for f in errors)


# --------------------------------------------------------------------------- #
# 2. Re-added live Layer 8 capital_manager registration -> FAIL
# --------------------------------------------------------------------------- #
def test_cap003_001_rejects_live_l8_capital_manager(monkeypatch):
    report = _run_scan({
        "backend_v2/core/lifecycle.py": (
            "from layer8_risk.capital_manager import CapitalManager\n"
            "container.register('capital_manager', "
            "lambda: CapitalManager(...))"
        ),
    }, monkeypatch)
    assert "CAP003-001" in _rules(report)
    assert report.has_error()


# --------------------------------------------------------------------------- #
# 3. Re-added live Layer 8 position_sizer shadow -> FAIL
# --------------------------------------------------------------------------- #
def test_cap003_002_rejects_live_l8_position_sizer(monkeypatch):
    report = _run_scan({
        "backend_v2/core/lifecycle.py": (
            "from ..layer8_risk.position_sizer import PositionSizer\n"
            "container.register('position_sizer', lambda: PositionSizer())"
        ),
    }, monkeypatch)
    assert "CAP003-002" in _rules(report)
    assert report.has_error()


# --------------------------------------------------------------------------- #
# 4. Re-added capital_orchestrator live registration -> FAIL
# --------------------------------------------------------------------------- #
def test_cap003_003_rejects_live_capital_orchestrator(monkeypatch):
    report = _run_scan({
        "backend_v2/core/application.py": (
            "orch = capital_orchestrator.CapitalOrchestrator()\n"
            "container.register('capital_orchestrator', lambda: orch)"
        ),
    }, monkeypatch)
    assert "CAP003-003" in _rules(report)
    assert report.has_error()


# --------------------------------------------------------------------------- #
# 5. Re-added live RiskRuntime wiring into the capital path -> FAIL
# --------------------------------------------------------------------------- #
def test_cap003_004_rejects_live_risk_runtime(monkeypatch):
    report = _run_scan({
        "backend_v2/core/lifecycle.py": (
            "runtime = risk_runtime.RiskRuntime(container)\n"
            "container.register('risk_runtime', lambda: runtime)"
        ),
    }, monkeypatch)
    assert "CAP003-004" in _rules(report)
    assert report.has_error()


# --------------------------------------------------------------------------- #
# 6. Legacy files merely present -> PASS (no false positive on file existence)
# --------------------------------------------------------------------------- #
def test_cap003_legacy_file_presence_not_violation(monkeypatch):
    """Deprecated-and-retained legacy modules may stay in-tree (documentation).

    The four canonical legacy files carry the ``[DEPRECATED] ... LEGACY``
    header and are expected to reference Layer 8 capital internally. Their mere
    presence / self-reference must NOT trigger a CAP-003 violation.
    """
    report = _run_scan({
        "backend_v2/layer8_risk/capital_manager.py": (
            "# [DEPRECATED] Layer 8 CapitalManager, LEGACY\n"
            "class CapitalManager: pass\n"
        ),
        "backend_v2/layer8_risk/position_sizer.py": (
            "# [DEPRECATED] Layer 8 PositionSizer, LEGACY\n"
            "class PositionSizer: pass\n"
        ),
        "backend_v2/layer8_risk/risk_runtime.py": (
            "# [DEPRECATED] Layer 8 RiskRuntime, LEGACY\n"
            "class RiskRuntime: pass\n"
        ),
        "backend_v2/layer19_capital/capital_orchestrator.py": (
            "# [DEPRECATED] CapitalOrchestrator, LEGACY\n"
            "class CapitalOrchestrator: pass\n"
        ),
    }, monkeypatch)
    assert not report.has_error(), (
        "\n".join(f"{f.rule}: {f.message}" for f in report.findings
                  if f.severity in ("ERROR", "CRITICAL"))
    )


# --------------------------------------------------------------------------- #
# 7. Docs / comments mentioning layer8 capital -> PASS
# --------------------------------------------------------------------------- #
def test_cap003_comments_docs_not_violation(monkeypatch):
    """Documentation/comments mentioning Layer 8 capital are not violations."""
    report = _run_scan({
        "docs/architecture.md": (
            "# Legacy design\n"
            "The old Layer 8 capital_manager/position_sizer were replaced by "
            "Layer 19. See capital_orchestrator for history."
        ),
    }, monkeypatch)
    # Non-.py files are not scanned by _iter_repo_source_files, but even if a
    # comment appears in a .py module it must not be a live registry call.
    assert not report.has_error()


# --------------------------------------------------------------------------- #
# 8. Deprecated-retained file WITH a live token is exempt (INFO, not ERROR)
# --------------------------------------------------------------------------- #
def test_cap003_deprecated_but_retained_is_exempt(monkeypatch):
    """A deprecated-and-retained module carrying a live token stays exempt."""
    report = _run_scan({
        "backend_v2/layer19_capital/capital_orchestrator.py": (
            "# [DEPRECATED] CapOrch, LEGACY\n"
            "from backend_v2.layer8_risk.capital_manager import CapitalManager\n"
            "class CapitalOrchestrator:\n"
            "    def x(self):\n"
            "        return CapitalManager()\n"
        ),
    }, monkeypatch)
    assert not report.has_error()
    # It is reported as INFO documentation-only allowance.
    infos = [f for f in report.findings if f.severity == "INFO"
             and "deprecated module" in f.message]
    assert infos, "Expected an INFO allowance for the deprecated-retained module"


# --------------------------------------------------------------------------- #
# 9. Layer 19 canonical owner is NOT flagged
# --------------------------------------------------------------------------- #
def test_cap003_l19_canonical_capital_not_flagged(monkeypatch):
    """Layer 19's own canonical capital_manager/position_sizer must not match.

    Layer 19 (ENG.CAPITAL) legitimately uses ``capital_manager`` / ``position_sizer``
    identifiers internally. These must NOT be flagged as Layer 8 violations.
    """
    report = _run_scan({
        "backend_v2/layer19_capital/capital_engine.py": (
            "class CapitalEngine:\n"
            "    def __init__(self):\n"
            "        self.position_sizer = PositionSizer()\n"
            "        self.capital_manager = CapitalManager()\n"
        ),
    }, monkeypatch)
    assert not report.has_error(), (
        "\n".join(f"{f.rule}: {f.message}" for f in report.findings
                  if f.severity in ("ERROR", "CRITICAL"))
    )


if __name__ == "__main__":
    pytest.main([__file__, "-q"])

