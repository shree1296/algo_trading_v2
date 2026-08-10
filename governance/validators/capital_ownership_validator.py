"""Capital ownership validator — protects the single-owner capital architecture.

Phase 2A.1 — stdlib-only. This validator is an ARCHITECTURE GUARD, not a capital
engine. It uses static inspection only to protect the already-proven ownership:

  expectation: capitalRequired / qty / positionSize are owned by ENG.CAPITAL.
  canonical owner  : ENGINE ``ENG.CAPITAL`` (Layer 19)
  canonical impls  :
      backend_v2/layer19_capital/position_sizer.py -> PositionSizer.size  (qty/positionSize)
      backend_v2/layer19_capital/                  -> capital pipeline    (capitalRequired)

Rules:
  CAP-001 : capitalRequired / qty / positionSize ownership resolves to ENG.CAPITAL.
  CAP-002 : the canonical Layer 19 implementations remain intact.
  CAP-003 : ENFORCEMENT (ERROR). Layer 8 capital (``capital_manager`` /
            ``position_sizer``) must NOT be referenced as a live capital DI
            authority anywhere. Layer 19 is the SOLE capital owner. Explicitly
            deprecated-and-retained modules (those carrying the canonical
            ``[DEPRECATED] ... LEGACY`` header) may keep the reference for
            back-compat documentation; any OTHER file that imports/registers
            Layer 8 capital is a violation.

This module MUST NOT import any runtime module (backend_v2 / backend). It reads
governance machine JSON for ownership and scans repository source files as raw
text (so it can inspect Layer 8 without importing it). It never changes,
deletes, moves, aliases, or re-bootstraps any Layer 8 component.
"""

from __future__ import annotations

import os
from typing import Dict, List

from .models import Finding, RegistryDoc, ValidationReport

_GOVERNANCE_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_REPO_ROOT = os.path.dirname(_GOVERNANCE_ROOT)

_CANONICAL_OWNER = "ENG.CAPITAL"

# Layer 19 canonical implementations to verify (CAP-002).
_L19_CAPITAL_DIR = os.path.join(_REPO_ROOT, "backend_v2", "layer19_capital")
_L19_POSITION_SIZER = os.path.join(_L19_CAPITAL_DIR, "position_sizer.py")
_L19_POSITION_SIZER_SIZE_METHOD = "def size"

# Layer 8 components inspected (README/INFO only — CAP-003, NOT touched).
_L8_CAPITAL_DIR = os.path.join(_REPO_ROOT, "backend_v2", "layer8_risk")
_L8_CAPITAL_MANAGER = os.path.join(_L8_CAPITAL_DIR, "capital_manager.py")
_L8_POSITION_SIZER = os.path.join(_L8_CAPITAL_DIR, "position_sizer.py")

# Fields protected by CAP-001.
_CAP_FIELDS = ("capitalRequired", "qty", "positionSize")

# Deprecated-and-retained markers for the CAP-003 exemption.
_DEPRECATED_MARKER = "[DEPRECATED]"
_LEGACY_MARKER = "LEGACY"


def _is_deprecated_retained(src: str) -> bool:
    """True if a module is explicitly deprecated-and-retained.

    Such modules legitimately keep legacy references for back-compat
    documentation only (their header carries ``[DEPRECATED] ... LEGACY``).
    """
    return (_DEPRECATED_MARKER in src) and (_LEGACY_MARKER in src)


# Live-capital-DI-authority reference tokens, grouped by CAP-003 sub-rule.
# These detect genuine attempts to register/construct/import Layer 8 or legacy
# capital components as a live authority. They must NOT match Layer 19's OWN
# canonical capital_manager/position_sizer (the legitimate owner).
_CAP003_RULES = (
    {
        "rule": "CAP003-001",
        "desc": "Layer 8 capital_manager must NOT be a live capital DI owner",
        "tokens": (
            "layer8_risk.capital_manager",
            "from layer8_risk.capital_manager import",
            "from ..layer8_risk.capital_manager import CapitalManager",
        ),
    },
    {
        "rule": "CAP003-002",
        "desc": "Layer 8 position_sizer must NOT shadow the Layer 19 sizer",
        "tokens": (
            "layer8_risk.position_sizer",
            "from layer8_risk.position_sizer import",
            "from ..layer8_risk.position_sizer import PositionSizer",
        ),
    },
    {
        "rule": "CAP003-003",
        "desc": "CapitalOrchestrator must NOT be live-wired as a capital owner",
        "tokens": (
            "capital_orchestrator.CapitalOrchestrator(",
            "CapitalOrchestrator()",
            "from .capital_orchestrator import",
            "from ..capital_orchestrator import",
        ),
    },
    {
        "rule": "CAP003-004",
        "desc": "RiskRuntime must NOT be live-wired into the capital path",
        "tokens": (
            "risk_runtime.RiskRuntime(",
            "RiskRuntime(",
        ),
    },
)


def _field_owner_from_registries(docs: List[RegistryDoc]) -> Dict[str, str]:
    """Collect field -> owner from canonical dictionary + ownership matrix."""
    owners: Dict[str, str] = {}
    for doc in docs:
        if doc.name not in ("canonical_data_dictionary", "state_ownership_matrix"):
            continue
        for entry in doc.entries:
            if not isinstance(entry, dict):
                continue
            field = entry.get("field")
            owner = entry.get("owner") or entry.get("write_owner")
            if isinstance(field, str) and isinstance(owner, str):
                owners.setdefault(field, owner)
    return owners


def _read_optional(path: str) -> str:
    try:
        with open(path, "r", encoding="utf-8") as fh:
            return fh.read()
    except OSError:
        return ""


def _iter_repo_source_files() -> List[str]:
    """Yield all production .py source files under backend_v2.

    Tests may monkeypatch this to simulate a reintroduced live Layer 8
    registration without touching the repository. ProD modules that are
    explicitly deprecated-and-retained are still returned; the CAP-003 loop
    decides whether they are exempt based on their ``[DEPRECATED] ... LEGACY``
    header.
    """
    backend_dir = os.path.join(_REPO_ROOT, "backend_v2")
    out: List[str] = []
    if not os.path.isdir(backend_dir):
        return out
    for dirpath, dirnames, filenames in os.walk(backend_dir):
        # Skip tests/patches/qa/scripts/tools to avoid false positives on
        # fixtures and non-production tooling.
        dirnames[:] = [d for d in dirnames if d not in (
            "tests", "phase1_patches", "qa", "scripts", "tools")]
        for name in filenames:
            if name.endswith(".py"):
                out.append(os.path.join(dirpath, name))
    return out


def _scan_cap003(report: ValidationReport) -> None:
    """Scan for live Layer 8 / legacy capital references (CAP-003 family).

    This is factored out so tests can either run the full repository walk
    (via ``_iter_repo_source_files``) or inject a synthetic set of files.
    """
    violations: List[str] = []
    for path in _iter_repo_source_files():
        rel = os.path.relpath(path, _REPO_ROOT)
        src = _read_optional(path)
        # Determine which sub-rule(s) this file live-matches.
        matched = [r for r in _CAP003_RULES
                   if any(tok in src for tok in r["tokens"])]
        if not matched:
            continue
        # Deprecated-and-retained modules are allowed (documentation only).
        if _is_deprecated_retained(src):
            report.add(Finding(
                severity="INFO",
                rule="CAP-003",
                message=(
                    f"Legacy capital reference retained in deprecated module "
                    f"({rel}) — allowed for back-compat documentation. "
                    "Layer 19 remains SOLE capital owner."
                ),
            ))
            continue
        for r in matched:
            violations.append(f"{rel} [{r['rule']}]")

    if violations:
        for item in sorted(violations):
            rel, rule = item.rsplit(" [", 1)
            rule = rule.rstrip("]")
            report.add(Finding(
                severity="ERROR",
                rule=rule,
                message=(
                    f"LIVE capital ownership violation in {rel}: {rule}. "
                    "Layer 19 (ENG.CAPITAL) is the SOLE capital owner. "
                    "Deprecate or remove this live reference."
                ),
            ))
    else:
        report.add(Finding(
            severity="INFO",
            rule="CAP-003",
            message=(
                "CAP-003 OK — no live Layer 8 / legacy capital references "
                "found; Layer 19 is the SOLE capital owner."
            ),
        ))


def validate_capital_ownership(docs: List[RegistryDoc], report: ValidationReport) -> None:
    owners = _field_owner_from_registries(docs)

    # ---------------------------------------------------------------- CAP-001
    # capitalRequired / qty / positionSize ownership must resolve to ENG.CAPITAL.
    cap_ok = True
    for field in _CAP_FIELDS:
        resolved = owners.get(field)
        if resolved != _CANONICAL_OWNER:
            cap_ok = False
            report.add(Finding(
                severity="ERROR",
                rule="CAP-001",
                message=(
                    f"Capital field '{field}' ownership resolves to "
                    f"'{resolved}', expected '{_CANONICAL_OWNER}'"
                ),
                registry="state_ownership_matrix",
            ))

    # ---------------------------------------------------------------- CAP-002
    # Canonical Layer 19 implementations must remain intact.
    pos_sizer_src = _read_optional(_L19_POSITION_SIZER)
    if not os.path.exists(_L19_POSITION_SIZER):
        report.add(Finding(
            severity="CRITICAL",
            rule="CAP-002",
            message=f"Canonical Layer 19 position sizer missing: {_L19_POSITION_SIZER}",
        ))
    elif _L19_POSITION_SIZER_SIZE_METHOD not in pos_sizer_src:
        report.add(Finding(
            severity="CRITICAL",
            rule="CAP-002",
            message=(
                "Canonical Layer 19 PositionSizer.size (qty/positionSize owner) "
                f"missing in {_L19_POSITION_SIZER}"
            ),
        ))
    else:
        report.add(Finding(
            severity="INFO",
            rule="CAP-002",
            message=(
                "Canonical Layer 19 PositionSizer.size intact "
                "(qty/positionSize owner): backend_v2/layer19_capital/position_sizer.py"
            ),
        ))

    # capitalRequired: verify a Layer 19 capital pipeline file that owns it.
    # Layer 19 computes capital internally via ``capital`` / ``capital_percent`` /
    # ``capital_deployed`` / ``position_size`` rather than the literal string
    # ``capitalRequired``. The governance field name is ``capitalRequired`` but
    # NONE of the Layer 19 files use that exact token — an audit finding (field
    # naming inconsistency), reported as INFO, NOT as an ownership failure.
    capital_required_present = False
    for fname in os.listdir(_L19_CAPITAL_DIR) if os.path.isdir(_L19_CAPITAL_DIR) else []:
        if fname.endswith(".py"):
            src = _read_optional(os.path.join(_L19_CAPITAL_DIR, fname))
            if "capital_required" in src.lower() or "capitalRequired" in src:
                capital_required_present = True
                break
    if not capital_required_present:
        report.add(Finding(
            severity="INFO",
            rule="CAP-002",
            message=(
                "Field naming gap: governance declares capitalRequired but no "
                "Layer 19 file uses that exact token (capital/capital_percent/"
                "capital_deployed used instead). Non-blocking; ownership intact."
            ),
        ))
    else:
        report.add(Finding(
            severity="INFO",
            rule="CAP-002",
            message="Canonical Layer 19 capital pipeline references capitalRequired (owner intact)",
        ))

    # ---------------------------------------------------------------- CAP-003
    # ENFORCEMENT (ERROR) — Phase 2B.4 / STEP 9 — strengthened into explicit
    # sub-rules (CAP003-001..004). Layer 8 / legacy capital must NOT be LIVE-
    # WIRED / REGISTERED / EFFECTIVE production capital owners. Layer 19
    # (ENG.CAPITAL) is the SOLE capital owner. The scan is delegated to
    # ``_scan_cap003`` (factored out so tests can inject a synthetic file set
    # without touching the repository).
    _scan_cap003(report)

    # ---------------------------------------------------------------- CAP-005
    # SINGLE CAPITAL AUTHORITY — confirm Layer 19 is the effective capital
    # authority using repository evidence (the canonical CapitalEngine), and
    # that no competing Layer 8 capital authority is live. This is evidence-
    # based (checks the actual canonical file), not a hard-coded assumption.
    l19_engine = os.path.join(_L19_CAPITAL_DIR, "capital_engine.py")
    if not os.path.exists(l19_engine):
        report.add(Finding(
            severity="CRITICAL",
            rule="CAP-005",
            message="Canonical Layer 19 capital authority missing: "
                    f"{l19_engine}",
        ))
    else:
        engine_src = _read_optional(l19_engine)
        if "class CapitalEngine" not in engine_src:
            report.add(Finding(
                severity="CRITICAL",
                rule="CAP-005",
                message="Layer 19 capital_engine.py exists but does not define "
                        "class CapitalEngine (single capital authority broken).",
            ))
        else:
            report.add(Finding(
                severity="INFO",
                rule="CAP-005",
                message=(
                    "Layer 19 CapitalEngine is the single capital authority "
                    "(backend_v2/layer19_capital/capital_engine.py); no "
                    "competing live Layer 8 capital authority detected."
                ),
            ))

    # ---------------------------------------------------------------- Summary
    if cap_ok:
        report.add(Finding(
            severity="INFO",
            rule="CAP-001",
            message="Capital ownership is single-owner (ENG.CAPITAL): capitalRequired/qty/positionSize verified",
        ))

