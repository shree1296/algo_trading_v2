"""Test: governance imports nothing from runtime; backend untouched."""

from __future__ import annotations

import os
import subprocess
import sys

from governance.validators import no_runtime_leak
from governance.validators.models import ValidationReport


def test_no_governance_runtime_imports():
    """Static leak scan must find no runtime imports in governance/."""
    report = ValidationReport()
    no_runtime_leak.scan_no_runtime_leak(report)
    errors = [f for f in report.findings if f.severity == "CRITICAL"]
    assert not errors, f"Runtime leaks: {[f.message for f in errors]}"


def test_no_runtime_module_imports_governance():
    """No backend_v2 module may import governance (guards the other direction)."""
    governance_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    project_root = os.path.dirname(governance_root)
    backend_v2 = os.path.join(project_root, "backend_v2")
    if not os.path.isdir(backend_v2):
        return  # backend_v2 not present; nothing to guard
    offenders = []
    for dirpath, _dirnames, filenames in os.walk(backend_v2):
        for name in filenames:
            if not name.endswith(".py"):
                continue
            path = os.path.join(dirpath, name)
            with open(path, "r", encoding="utf-8") as fh:
                for line in fh:
                    stripped = line.strip()
                    if stripped.startswith(("import governance", "from governance")):
                        offenders.append(f"{path}: {stripped}")
    assert not offenders, "backend_v2 imports governance:\n" + "\n".join(offenders)


def test_backend_v2_has_no_eventbus():
    """Phase-aware architecture test for the Enterprise Event Bus.

    Phase 0 (accepted baseline): ``backend_v2/eventbus`` was rolled back to
    ``phase1_patches/eventbus`` and the active codebase was governance-only.

    Phase 1 (current baseline): the Enterprise Event Bus has been intentionally
    restored as an additive, governance-compliant runtime module. The legacy
    ``backend_v2/core/event_bus.py`` remains the primary delivery path and is
    untouched (backward compatible). Governance validators remain stdlib-only
    and never import runtime Event Bus modules.

    This test validates the Phase 1 architectural contract rather than a
    historical Phase 0 state:
      1. The enterprise bus package exists (additive Phase 1 module).
      2. The legacy ``core/event_bus.py`` still exists (backward compat).
      3. A rollback copy is preserved under ``phase1_patches/eventbus`` so the
         Phase 0 baseline remains reproducible.
      4. No governance validator imports ``backend_v2.eventbus`` (isolation).
    """
    project_root = os.path.dirname(os.path.dirname(
        os.path.dirname(os.path.abspath(__file__))))
    eventbus_path = os.path.join(project_root, "backend_v2", "eventbus")
    legacy_bus = os.path.join(project_root, "backend_v2", "core", "event_bus.py")
    patches = os.path.join(project_root, "phase1_patches", "eventbus")

    # Phase 1: enterprise bus is an additive runtime module.
    assert os.path.isdir(eventbus_path), (
        "Phase 1 baseline requires backend_v2/eventbus to exist (additive bus)"
    )

    # Backward compatibility: the legacy bus must remain untouched.
    assert os.path.exists(legacy_bus), (
        "Legacy backend_v2/core/event_bus.py must be preserved (backward compat)"
    )

    # Rollback reproducibility: Phase 0 baseline is recoverable from patches.
    assert os.path.isdir(patches), (
        "phase1_patches/eventbus must preserve the Phase 1 modules for rollback"
    )

    # Governance isolation: no governance validator may import backend_v2.eventbus.
    governance_root = os.path.join(project_root, "governance")
    offenders = []
    for dirpath, _dirnames, filenames in os.walk(governance_root):
        for name in filenames:
            if not name.endswith(".py"):
                continue
            path = os.path.join(dirpath, name)
            with open(path, "r", encoding="utf-8") as fh:
                for line in fh:
                    stripped = line.strip()
                    if stripped.startswith(("import backend_v2.eventbus",
                                            "from backend_v2.eventbus")):
                        offenders.append(f"{path}: {stripped}")
    assert not offenders, (
        "governance/ must not import backend_v2.eventbus:\n" + "\n".join(offenders)
    )

