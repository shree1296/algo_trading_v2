"""Decision ownership validator — protects the single final-decision owner.

Phase 2A.2 — stdlib-only. ARCHITECTURE GUARD (not a decision engine). Static
inspection only. It protects the already-proven decision ownership:

  expectation: the FINAL trading decision (``decision_state`` ACCEPT/REJECT/
  WATCH/WAIT/... on the canonical API) is produced ONLY by the Layer 19 EV
  Engine (``EVEngine._decide`` -> ``DecisionState.from_legacy``).

  RAW SIGNAL      : ``SignalEngine`` produces ``signal.action`` (BUY/SELL/NEUTRAL)
                    and a ``confirmed`` observability flag. This is a RAW_SIGNAL,
                    NOT a final decision, and does NOT set ``decision_state``.
  FINAL DECISION  : ``EVEngine._decide`` -> ``ExpectedValueResult.decision_state``
                    (ENG.CAPITAL / Layer 19). Single producer.

Rules:
  DEC-001 : the canonical final-decision file/class/method remain intact
            (backend_v2/layer19_capital/ev_engine.py::EVEngine._decide).
  DEC-002 : SignalEngine must NOT write ``decision_state`` (RAW_SIGNAL only);
            it must remain a consumer/publisher of signal.action.
  DEC-003 : detect any module OUTSIDE the Layer 19 canonical decision path that
            independently writes ``decision_state`` (a duplicate final-decision
            producer). Distinguish calc vs transform vs persist vs display.
  DEC-004 : WARNING (non-blocking) — the governance decision_registry does not
            declare which engine owns the FINAL decision_state. The validator
            establishes ownership from source evidence; the registry gap stays
            visible for governance review.

This module MUST NOT import any runtime module (backend_v2 / backend). It reads
governance machine JSON for registry context and scans repository source files
as raw text. It never reimplements a decision formula.
"""

from __future__ import annotations

import os
import re
from typing import Any, Dict, List

from .models import Finding, RegistryDoc, ValidationReport

_GOVERNANCE_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_REPO_ROOT = os.path.dirname(_GOVERNANCE_ROOT)

# Canonical final-decision owner (Layer 19 / ENG.CAPITAL).
_CANONICAL_DECISION_FILE = os.path.join(
    _REPO_ROOT, "backend_v2", "layer19_capital", "ev_engine.py"
)
_CANONICAL_TRACE_FILE = os.path.join(
    _REPO_ROOT, "backend_v2", "layer19_capital", "decision_trace.py"
)
_CANONICAL_EV_MODELS_FILE = os.path.join(
    _REPO_ROOT, "backend_v2", "layer19_capital", "expected_value_models.py"
)
_DECISION_CLASS = "EVEngine"
_DECISION_METHOD = "def _decide"

# SignalEngine (RAW_SIGNAL) — must NOT write decision_state.
_SIGNAL_FILE = os.path.join(
    _REPO_ROOT, "backend_v2", "layer7_signals", "signal_engine.py"
)

# decision_state write pattern (assignment in source).
_DECISION_STATE_WRITE = re.compile(
    r"(?:decision_state\s*[:=]\s*|\.decision_state\s*=\s*)", re.IGNORECASE
)


def _iter_repo_source_files() -> List[str]:
    root = os.path.join(_REPO_ROOT, "backend_v2")
    out: List[str] = []
    if not os.path.isdir(root):
        return out
    for dirpath, _dirnames, filenames in os.walk(root):
        for name in filenames:
            if name.endswith(".py"):
                out.append(os.path.join(dirpath, name))
    return out


def _read(path: str) -> str:
    with open(path, "r", encoding="utf-8") as fh:
        return fh.read()


def _read_optional(path: str) -> str:
    try:
        return _read(path)
    except OSError:
        return ""


def _decision_registry_has_final_owner(docs: List[RegistryDoc]) -> bool:
    """Whether decision_registry declares a FINAL decision_state owner.

    The registry lists per-stage decision owners (SCANNER/PROBABILITY/BRAIN/
    RISK/CAPITAL/EXECUTION) but none is the FINAL decision_state producer. This
    helper returns True only if a record explicitly names the canonical owner
    (ENG.CAPITAL) for a 'final decision' / 'decision_state' concept.
    """
    for doc in docs:
        if doc.name != "decision_registry":
            continue
        for entry in doc.entries:
            if not isinstance(entry, dict):
                continue
            owner = entry.get("owner")
            decision = str(entry.get("decision") or "")
            outputs = entry.get("outputs") or []
            concepts = " ".join([decision] + ([str(o) for o in outputs] if isinstance(outputs, list) else []))
            if owner == "ENG.CAPITAL" and (
                "decision_state" in concepts.lower()
                or "final" in concepts.lower()
                or "trade" in concepts.lower()
            ):
                return True
    return False


def validate_decision_ownership(docs: List[RegistryDoc], report: ValidationReport) -> None:
    # ---------------------------------------------------------------- DEC-001
    # Canonical final-decision producer must remain intact.
    canonical_abs = os.path.normpath(_CANONICAL_DECISION_FILE)
    if not os.path.exists(canonical_abs):
        report.add(Finding(
            severity="CRITICAL",
            rule="DEC-001",
            message=(f"Canonical final-decision owner file missing: {canonical_abs}"),
        ))
    else:
        src = _read(canonical_abs)
        has_class = _DECISION_CLASS in src
        has_method = _DECISION_METHOD in src
        has_state_write = bool(_DECISION_STATE_WRITE.search(src))
        if not (has_class and has_method and has_state_write):
            report.add(Finding(
                severity="CRITICAL",
                rule="DEC-001",
                message=(
                    "Canonical final-decision producer must be "
                    f"{_DECISION_CLASS}._decide writing decision_state in "
                    f"{os.path.relpath(canonical_abs, _REPO_ROOT)}"
                ),
            ))
        else:
            report.add(Finding(
                severity="INFO",
                rule="DEC-001",
                message=(
                    "Canonical final-decision owner intact: "
                    "backend_v2/layer19_capital/ev_engine.py::EVEngine._decide "
                    "(decision_state producer)"
                ),
            ))

    # ---------------------------------------------------------------- DEC-002
    # SignalEngine (RAW_SIGNAL) must NOT write decision_state.
    sig_src = _read_optional(_SIGNAL_FILE)
    if sig_src:
        if _DECISION_STATE_WRITE.search(sig_src):
            report.add(Finding(
                severity="ERROR",
                rule="DEC-002",
                message=(
                    "SignalEngine writes decision_state; it must remain a "
                    "RAW_SIGNAL producer (signal.action) only. Final decision "
                    "authority is EVEngine._decide."
                ),
            ))
        else:
            report.add(Finding(
                severity="INFO",
                rule="DEC-002",
                message=(
                    "SignalEngine is RAW_SIGNAL-only (signal.action); it does "
                    "not write decision_state. Final decision intact."
                ),
            ))
    else:
        report.add(Finding(
            severity="WARNING",
            rule="DEC-002",
            message=f"SignalEngine file not found: {_SIGNAL_FILE}",
        ))

    # ---------------------------------------------------------------- DEC-003
    # Detect duplicate decision_state producers OUTSIDE the canonical path.
    # Allowed writers (the canonical decision path):
    allowed = {
        os.path.normpath(_CANONICAL_DECISION_FILE),
        os.path.normpath(_CANONICAL_TRACE_FILE),
        os.path.normpath(_CANONICAL_EV_MODELS_FILE),
        os.path.normpath(_SIGNAL_FILE),  # must be clean (checked above)
    }
    duplicate_writers: List[str] = []
    for path in _iter_repo_source_files():
        abs_path = os.path.normpath(path)
        if abs_path in allowed:
            continue
        try:
            src = _read(path)
        except OSError:
            continue
        if _DECISION_STATE_WRITE.search(src):
            duplicate_writers.append(os.path.relpath(path, _REPO_ROOT))

    if duplicate_writers:
        for rel in duplicate_writers:
            report.add(Finding(
                severity="WARNING",
                rule="DEC-003",
                message=(
                    "Possible duplicate decision_state writer outside canonical "
                    f"decision path: {rel}. Verify whether it is a consumer/"
                    "transformer/persist/display (legit) vs a recompute (duplicate)."
                ),
            ))
    else:
        report.add(Finding(
            severity="INFO",
            rule="DEC-003",
            message="No duplicate decision_state producer detected outside the canonical decision path",
        ))

    # ---------------------------------------------------------------- DEC-004
    # Registry gap (WARNING, non-blocking): decision_registry does not declare
    # the FINAL decision_state owner. Ownership is proven from source, not the
    # registry; the gap stays reviewable.
    if not _decision_registry_has_final_owner(docs):
        report.add(Finding(
            severity="WARNING",
            rule="DEC-004",
            message=(
                "governance decision_registry does not declare which engine owns "
                "the FINAL decision_state. Source evidence: EVEngine._decide "
                "(ENG.CAPITAL / Layer 19). Registry gap is reviewable, not "
                "gate-blocking."
            ),
            registry="decision_registry",
        ))
    else:
        report.add(Finding(
            severity="INFO",
            rule="DEC-004",
            message="decision_registry declares the FINAL decision_state owner (ENG.CAPITAL)",
        ))
