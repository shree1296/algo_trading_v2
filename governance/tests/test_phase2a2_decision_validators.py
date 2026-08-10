"""Tests for the Phase 2A.2 decision-ownership and decision-trace validators.

These validate:
  1. both validators produce zero ERROR on the clean governance tree
  2. the canonical final-decision producer (EVEngine._decide) is detected
  3. a simulated duplicate decision_state writer is detected as a WARNING
  4. DecisionTrace is a frozen, observation-only immutable artifact
  5. the CAP-003 DI correction (current effective owner = Layer 8) is provable.

The CAP-003 determinism test proves the DI policy (first-registration-wins) by
reading backend source as raw text — it never imports or runs any runtime module.
"""
from __future__ import annotations

import os

import pytest

from governance.validators.models import ValidationReport
from governance.validators import (
    decision_ownership_validator,
    decision_trace_validator,
)

_REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def _read_relative(path: str) -> str:
    with open(os.path.join(_REPO_ROOT, path), "r", encoding="utf-8") as fh:
        return fh.read()


# --------------------------------------------------------------------------- #
# 1. Clean-tree validators produce zero ERROR
# --------------------------------------------------------------------------- #
def test_decision_validators_no_errors_on_clean_tree(machine_registries):
    """Both Phase 2A.2 validators must report zero ERROR/CRITICAL on the tree."""
    report = ValidationReport()
    decision_ownership_validator.validate_decision_ownership(machine_registries, report)
    decision_trace_validator.validate_decision_trace(machine_registries, report)
    errors = [f for f in report.findings if f.severity in ("ERROR", "CRITICAL")]
    assert not errors, "\n".join(f"{f.severity} {f.rule}: {f.message}" for f in errors)


# --------------------------------------------------------------------------- #
# 2. Canonical final-decision producer is detected and intact
# --------------------------------------------------------------------------- #
def test_canonical_decision_producer_intact():
    """EVEngine._decide must exist and write decision_state."""
    src = _read_relative("backend_v2/layer19_capital/ev_engine.py")
    assert "class EVEngine" in src
    assert "def _decide" in src
    assert "decision_state" in src


# --------------------------------------------------------------------------- #
# 3. Duplicate decision_state writer is detected
# --------------------------------------------------------------------------- #
def test_duplicate_decision_state_writer_detected(monkeypatch):
    """A module outside the canonical path writing decision_state is flagged.

    We monkeypatch the validator's repo-walk so it only sees one non-canonical
    file whose content writes ``decision_state``. The DEC-003 rule must flag it
    as a possible duplicate producer.
    """
    report = ValidationReport()
    fake_rel = "backend_v2/some_engine.py"
    fake_abs = os.path.join(_REPO_ROOT, fake_rel)

    monkeypatch.setattr(
        decision_ownership_validator,
        "_iter_repo_source_files",
        lambda: [fake_abs],
    )
    monkeypatch.setattr(
        decision_ownership_validator,
        "_read",
        lambda p: "class BadEngine:\n    def decide(self):\n        decision_state = 'ACCEPT'\n",
    )

    decision_ownership_validator.validate_decision_ownership([], report)
    warnings = [f for f in report.findings if f.rule == "DEC-003"
                and f.severity == "WARNING"]
    assert warnings, "Expected a DEC-003 WARNING for a duplicate decision_state writer"


# --------------------------------------------------------------------------- #
# 4. DecisionTrace is frozen, observation-only, and does not own state
# --------------------------------------------------------------------------- #
def test_decision_trace_is_frozen_observation_only():
    """DecisionTrace must be frozen, not compute intelligence, not mutate state."""
    trace = _read_relative("backend_v2/layer19_capital/decision_trace.py")
    # frozen immutability
    assert "frozen=True" in trace or "@dataclass(frozen=True)" in trace
    # no decision_state mutation
    assert "decision_state =" not in trace and ".decision_state =" not in trace
    # no compute methods
    for method in ("def compute", "def calculate", "def derive", "def recompute", "def size"):
        assert method not in trace, f"DecisionTrace must not declare {method}"


# --------------------------------------------------------------------------- #
# 5. CAP-003 DI determinism (Layer 19 is the single capital owner)
# --------------------------------------------------------------------------- #
def test_cap003_effective_owner_is_layer19():
    """Prove the CAP-003 correction without executing runtime modules.

    CAP-003 C2 (P0): Layer 8 is the RISK authority only. It does NOT register
    a capital_manager or position_sizer DI key. Layer 19 is the single capital
    authority, and its registrations become the effective canonical DI keys
    (first-registration-wins). The broken RiskRuntime wrapper is excluded from
    the live bootstrap (RiskManager remains the risk authority).
    """
    lifecycle = _read_relative("backend_v2/core/lifecycle.py")

    # Layer 8 must NOT register capital keys (removed shadow).
    assert "layer8_risk.capital_manager" not in lifecycle
    assert "layer8_risk.position_sizer" not in lifecycle

    # Layer 19 is the single capital owner and registers capital_manager.
    assert "layer19_capital.capital_manager" in lifecycle

    # The broken RiskRuntime must NOT be wired into the live bootstrap;
    # RiskManager is the risk authority.
    assert "RiskRuntime" not in lifecycle.split("_bootstrap_layer8")[1].split(
        "def _bootstrap_layer9"
    )[0]
    assert "RiskManager" in lifecycle

    # The DI container's register() default is overwrite=False (first wins).
    container = _read_relative("backend_v2/core/dependency_container.py")
    assert "def register" in container
    assert "overwrite: bool = False" in container

    # Layer 19's CapitalEngine is the consolidated capital authority and
    # carries the capital primitives (position_sizer, ev_engine, competition).
    engine = _read_relative("backend_v2/layer19_capital/capital_engine.py")
    assert "position_sizer" in engine
    assert "ev_engine" in engine
    assert "competition" in engine


if __name__ == "__main__":
    pytest.main([__file__, "-q"])
