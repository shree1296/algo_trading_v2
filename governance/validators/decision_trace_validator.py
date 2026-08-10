"""Decision trace validator — protects the immutable canonical decision artifact.

Phase 2A.2 — stdlib-only. ARCHITECTURE GUARD (not a trace engine). Static
inspection only. It protects the already-proven design:

  expectation: ``DecisionTrace`` (backend_v2/layer19_capital/decision_trace.py)
  is an immutable (frozen) observation record produced ONCE by the EV Engine. It
  must NOT compute EV/probability/capital/signal, must NOT mutate decision
  state, and must reference (not own) upstream values.

  classification (from the Decision-Trace audit):
    A) OBSERVATION        : trace stores upstream results (OK)
    B) OBSERVATION+PERSIST : trace delegates persistence to a repository (OK)
    C) COMPUTE            : trace independently computes EV/prob/capital/signal (VIOLATION)
    D) STATE_OWNER        : trace mutates decision_state (VIOLATION)

Rules:
  TRACE-001 : DecisionTrace must not compute EV / probability / capital /
              signal (no compute methods, no formula tokens).
  TRACE-002 : DecisionTrace field sources resolve to upstream owners; it must
              not recompute them (frozen dataclass, no derived-math methods).
  TRACE-003 : DecisionTrace must not mutate decision state (frozen; no
              decision_state writer).
  TRACE-004 : NOTE (INFO) — the ``decision_trace`` key inside SignalEngine
              metadata is a serialization/observability label, NOT the canonical
              DecisionTrace; it must not be mistaken for the artifact.

This module MUST NOT import any runtime module (backend_v2 / backend). It scans
repository source files as raw text. It never changes the trace.
"""

from __future__ import annotations

import os
import re
from typing import List

from .models import Finding, RegistryDoc, ValidationReport

_GOVERNANCE_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_REPO_ROOT = os.path.dirname(_GOVERNANCE_ROOT)

_CANONICAL_TRACE_FILE = os.path.join(
    _REPO_ROOT, "backend_v2", "layer19_capital", "decision_trace.py"
)
_SIGNAL_FILE = os.path.join(
    _REPO_ROOT, "backend_v2", "layer7_signals", "signal_engine.py"
)

# Prohibited compute tokens inside DecisionTrace (it must be pure observation).
_PROHIBITED_COMPUTE = re.compile(
    r"(?:compute_ev|calculate_ev|expected_value\s*[:=]\s*.+win_probability|"
    r"probability\s*\*\s*(?:reward|payoff|profit|avg_win)|"
    r"win_probability\s*\*\s*(?:average_win|avg_win)|"
    r"p_win\s*\*\s*reward|position_size\s*[:=]\s*.+risk_per_unit|"
    r"qty\s*[:=]\s*.+risk_per_unit)",
    re.IGNORECASE,
)

# decision_state write pattern (trace must not mutate decision state).
# Refined to catch ACTUAL mutation — instance attribute assignment
# (``self.decision_state = ...`` / ``obj.decision_state = ...``) or a bare
# assignment (``decision_state = ...``) — while NOT flagging the frozen
# dataclass FIELD DECLARATION (``decision_state: Optional[str] = None``),
# which is a pure observation record, not a mutation.
_DECISION_STATE_WRITE = re.compile(
    r"(?:\.decision_state\s*=\s*|(?<!:)\bdecision_state\s*=\s*)",
    re.IGNORECASE,
)

# Compute-method names that would make the trace a calculation engine.
_PROHIBITED_METHODS = re.compile(
    r"\bdef\s+(?:compute|calculate|derive|recompute|size|evaluate)\b", re.IGNORECASE
)


def _read_optional(path: str) -> str:
    try:
        with open(path, "r", encoding="utf-8") as fh:
            return fh.read()
    except OSError:
        return ""


def validate_decision_trace(docs: List[RegistryDoc], report: ValidationReport) -> None:
    # ---------------------------------------------------------------- TRACE-001
    # DecisionTrace must not independently compute EV/prob/capital/signal.
    trace = _read_optional(_CANONICAL_TRACE_FILE)
    if not trace:
        report.add(Finding(
            severity="CRITICAL",
            rule="TRACE-001",
            message=f"Canonical DecisionTrace file missing: {_CANONICAL_TRACE_FILE}",
        ))
        return

    compute_hits = _PROHIBITED_COMPUTE.findall(trace)
    method_hits = _PROHIBITED_METHODS.findall(trace)
    if compute_hits or method_hits:
        report.add(Finding(
            severity="ERROR",
            rule="TRACE-001",
            message=(
                "DecisionTrace must be a pure observation record; it must not "
                f"compute EV/probability/capital/signal. Found compute pattern(s): "
                f"formula={len(compute_hits)}, compute-method(s)={method_hits} in "
                "backend_v2/layer19_capital/decision_trace.py"
            ),
        ))
    else:
        report.add(Finding(
            severity="INFO",
            rule="TRACE-001",
            message=(
                "DecisionTrace is a pure observation record (no EV/prob/capital/"
                "signal computation)"
            ),
        ))

    # ---------------------------------------------------------------- TRACE-002
    # DecisionTrace must be frozen (immutable) and reference upstream owners.
    is_frozen = "frozen=True" in trace or "@dataclass(frozen=True)" in trace
    if not is_frozen:
        report.add(Finding(
            severity="ERROR",
            rule="TRACE-002",
            message=(
                "DecisionTrace must be an immutable (frozen) dataclass so "
                "downstream consumers cannot mutate the canonical artifact"
            ),
        ))
    else:
        report.add(Finding(
            severity="INFO",
            rule="TRACE-002",
            message="DecisionTrace is frozen (immutable) — field sources are upstream-owned references",
        ))

    # ---------------------------------------------------------------- TRACE-003
    # DecisionTrace must not mutate decision state.
    if _DECISION_STATE_WRITE.search(trace):
        report.add(Finding(
            severity="ERROR",
            rule="TRACE-003",
            message=(
                "DecisionTrace must not write decision_state; it is an immutable "
                "observation record. Decision state is owned by EVEngine._decide."
            ),
        ))
    else:
        report.add(Finding(
            severity="INFO",
            rule="TRACE-003",
            message="DecisionTrace does not mutate decision_state (observation-only)",
        ))

    # ---------------------------------------------------------------- TRACE-004
    # NOTE: SignalEngine metadata 'decision_trace' key is a serialization label,
    # NOT the canonical DecisionTrace artifact.
    sig_src = _read_optional(_SIGNAL_FILE)
    if sig_src and "decision_trace" in sig_src:
        report.add(Finding(
            severity="INFO",
            rule="TRACE-004",
            message=(
                "SignalEngine metadata carries a 'decision_trace' key as an "
                "observability/serialization label. It is NOT the canonical "
                "immutable DecisionTrace artifact (which is produced only by the "
                "EV Engine). Do not merge these concepts."
            ),
        ))
    else:
        report.add(Finding(
            severity="INFO",
            rule="TRACE-004",
            message="No SignalEngine 'decision_trace' metadata key collision detected",
        ))
