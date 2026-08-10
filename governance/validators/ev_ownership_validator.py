"""EV ownership validator — protects the single-owner EV architecture.

Phase 2A.1 — stdlib-only. This validator is an ARCHITECTURE GUARD, not an EV
engine. It uses static inspection only to protect the already-proven ownership:

  expectation: EV is computed ONLY by the canonical Layer 19 EV Engine.
  canonical owner : ENGINE ``ENG.CAPITAL`` (Layer 19)
  canonical calc  : ``backend_v2/layer19_capital/ev_engine.py`` -> EVEngine.compute_ev
  consumers       : may READ / consume EV, but must NOT independently recompute it.

Rules:
  EV-001 : expectedValue / ev / expected_value ownership resolves to ENG.CAPITAL.
  EV-002 : the canonical EV calculation remains owned by ev_engine.EVEngine.compute_ev.
  EV-003 : detect any additional EV calculation/formula outside the canonical
           Layer 19 EVEngine implementation.

This module MUST NOT import any runtime module (backend_v2 / backend). It reads
governance machine JSON for ownership and scans repository source files as raw
text. It never reimplements an EV formula.
"""

from __future__ import annotations

import os
import re
from typing import Dict, List

from .models import Finding, RegistryDoc, ValidationReport

_GOVERNANCE_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_REPO_ROOT = os.path.dirname(_GOVERNANCE_ROOT)

# Canonical EV owner + implementation.
_CANONICAL_OWNER = "ENG.CAPITAL"
_CANONICAL_EV_FILE = os.path.join(
    _REPO_ROOT, "backend_v2", "layer19_capital", "ev_engine.py"
)
_CANONICAL_EV_CLASS = "EVEngine"
_CANONICAL_EV_METHOD = "compute_ev"

# EV field aliases protected by EV-001.
_EV_FIELDS = ("expectedValue", "ev", "expected_value")

# EV aliases under protection.
_EV_ALIASES = ("ev", "expected_value", "expectedValue", "expectedvalue")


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


def _iter_repo_source_files() -> List[str]:
    """Yield absolute paths to every *.py under backend_v2 (source-of-truth scan).

    Only backend source is scanned for duplicate EV math. Governance/governance
    itself is governance-owned and excluded (it must stay runtime-free).
    """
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


def validate_ev_ownership(docs: List[RegistryDoc], report: ValidationReport) -> None:
    owners = _field_owner_from_registries(docs)

    # ---------------------------------------------------------------- EV-001
    # expectedValue / ev / expected_value ownership must resolve to ENG.CAPITAL.
    ev_ok = True
    canonical_ev_owner = owners.get("expectedValue")
    for field in _EV_FIELDS:
        if field in ("ev", "expected_value"):
            # ``ev`` / ``expected_value`` are runtime aliases; their canonical
            # owning FIELD in the registries is ``expectedValue``. Verify it.
            resolved = canonical_ev_owner
        else:
            resolved = owners.get(field)
        if resolved != _CANONICAL_OWNER:
            ev_ok = False
            report.add(Finding(
                severity="ERROR",
                rule="EV-001",
                message=(
                    f"EV field '{field}' ownership resolves to "
                    f"'{resolved}', expected '{_CANONICAL_OWNER}'"
                ),
                registry="state_ownership_matrix",
                entry_id=f"FIELD.OPPORTUNITY.EXPECTED.VALUE",
            ))

    # ---------------------------------------------------------------- EV-002
    # The canonical EV calculation must remain owned by
    # backend_v2/layer19_capital/ev_engine.py -> EVEngine.compute_ev.
    if not os.path.exists(_CANONICAL_EV_FILE):
        report.add(Finding(
            severity="CRITICAL",
            rule="EV-002",
            message=(
                f"Canonical EV owner file missing: {_CANONICAL_EV_FILE}"
            ),
        ))
    else:
        src = _read(_CANONICAL_EV_FILE)
        has_class = _CANONICAL_EV_CLASS in src
        has_method = _CANONICAL_EV_METHOD in src
        if not (has_class and has_method):
            report.add(Finding(
                severity="CRITICAL",
                rule="EV-002",
                message=(
                    "Canonical EV engine missing "
                    f"{_CANONICAL_EV_CLASS}.{_CANONICAL_EV_METHOD} "
                    f"in {_CANONICAL_EV_FILE}"
                ),
            ))
        else:
            report.add(Finding(
                severity="INFO",
                rule="EV-002",
                message=(
                    "Canonical EV owner intact: "
                    "backend_v2/layer19_capital/ev_engine.py::EVEngine.compute_ev"
                ),
            ))

    # ---------------------------------------------------------------- EV-003
    # Detect additional EV calculation/formula OUTSIDE the canonical file.
    # This is a heuristic static guard: look for EV-ish assignment patterns or
    # lifecycle functions that recompute EV in any other backend module.
    duplicate_found = False
    canonical_abs = os.path.normpath(_CANONICAL_EV_FILE)
    # Trend-based token groups commonly co-located with independent EV math.
    ev_compute_token = re.compile(
        r"(?:compute_ev|calculate_ev|expected_value\s*[:=]\s*.+"
        r"win_probability|probability\s*\*\s*(?:reward|payoff|profit|avg_win)|"
        r"win_probability\s*\*\s*(?:average_win|avg_win)|"
        r"p_win\s*\*\s*reward)",
        re.IGNORECASE,
    )
    for path in _iter_repo_source_files():
        if os.path.normpath(path) == canonical_abs:
            continue
        try:
            src = _read(path)
        except OSError:
            continue
        # A file is a viable DUPLICATE candidate if it contains an EV alias
        # AND a compute-like EV pattern. Skip pure consumers (reads of
        # expected_value) — they do not recompute.
        has_ev_alias = any(a.lower() in src.lower() for a in _EV_ALIASES)
        if not has_ev_alias:
            continue
        hits = [m for m in ev_compute_token.finditer(src)]
        if hits:
            duplicate_found = True
            rel = os.path.relpath(path, _REPO_ROOT)
            report.add(Finding(
                severity="WARNING",
                rule="EV-003",
                message=(
                    "Possible duplicate EV computation outside canonical "
                    f"owner: {rel} ({len(hits)} pattern hit(s)). Verify before "
                    "deleting — may be a legitimate consumer."
                ),
            ))

    # ---------------------------------------------------------------- Summary
    if ev_ok and not duplicate_found:
        report.add(Finding(
            severity="INFO",
            rule="EV-001",
            message="EV ownership is single-owner (ENG.CAPITAL): no duplicate EV calculation detected",
        ))

