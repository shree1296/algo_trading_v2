#!/usr/bin/env python3
"""Audit Layer 19 capital ownership — find capital calculation leftovers outside Layer 19.

Scans backend_v2 for capital-domain field usage. Reports where each field is
referenced so we can confirm:
  - Layer 19 (layer19_capital/) is the ONLY place that COMPUTES values.
  - Layer 8 (risk_engine) and PortfolioService only READ / project them.

Run: python audit_capital_ownership.py
"""
from __future__ import annotations

import os
import re
import sys
import keyword
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BACKEND = ROOT / "backend_v2"

# Capital-domain fields owned by Layer 19. Any occurrence OUTSIDE layer19_capital
# should be READ-ONLY (projection / consumption), never a mutation/assignment.
CAPITAL_FIELDS = [
    "allocated_capital",
    "available_capital",
    "capital_allocation_percent",
    "position_size",
    "risk_reward_ratio",
    "max_exposure",
]

# Business-logic / computation keywords that indicate OWNERSHIP (should only
# appear inside layer19_capital).
OWNER_PATTERNS = [
    r"calculate_position_size",
    r"def\s+.*size\b",
    r"deployable\s*=",
    r"max_risk\s*=",
    r"risk_per_trade",
]

# Module references that LEGITIMATELY consume the contract (whitelist).
CONSUMER_WHITELIST = {
    "layer8_risk/risk_engine.py",
    "services/portfolio_service.py",
}

# Simple AST-ish check: is this line an ASSIGNMENT to a capital field?
_ASSIGN_RE = re.compile(r"^\s*(?P<name>[A-Za-z_][A-Za-z0-9_\.\[\]\'\"]*?)\s*=")


def is_identifier(s: str) -> bool:
    """True if s is a plain Python identifier (no dots/brackets)."""
    return bool(s) and s.replace("_", "").isalnum() and not s[0].isdigit() and not keyword.iskeyword(s)


def audit() -> int:
    findings: list[str] = []
    owner_files: list[str] = []
    consumer_reads: list[str] = []
    consumer_writes: list[str] = []

    for dp, _dn, fn in os.walk(BACKEND):
        for f in fn:
            if not f.endswith(".py"):
                continue
            full = Path(dp) / f
            rel = full.relative_to(BACKEND).as_posix()
            try:
                lines = full.read_text(encoding="utf-8", errors="ignore").splitlines()
            except Exception:
                continue

            is_layer19 = ("layer19_capital" in rel) or (rel == "layer8_risk/risk_engine.py")
            for i, ln in enumerate(lines, 1):
                stripped = ln.strip()
                if not stripped or stripped.startswith("#"):
                    continue

                # 1) Ownership-pattern scan (computation keywords)
                for pat in OWNER_PATTERNS:
                    if re.search(pat, ln):
                        if is_layer19:
                            owner_files.append(f"{rel}:{i}: {stripped}")
                        else:
                            findings.append(
                                f"[OWNERSHIP-LEAK] {rel}:{i}: {stripped} (capital math outside Layer 19)"
                            )

                # 2) Capital-field reference scan
                for field in CAPITAL_FIELDS:
                    if field not in ln:
                        continue
                    # Detect assignment to a plain identifier of this field.
                    m = _ASSIGN_RE.match(ln)
                    assigned = None
                    if m:
                        candidate = m.group("name").strip().strip("'\"")
                        if is_identifier(candidate) and candidate == field:
                            assigned = field
                    if assigned:
                        if is_layer19:
                            owner_files.append(f"{rel}:{i}: {stripped}  [WRITE]")
                        else:
                            consumer_writes.append(f"{rel}:{i}: {stripped}  [WRITE]")
                    else:
                        consumer_reads.append(f"{rel}:{i}: {stripped}  [READ]")

    print("=" * 78)
    print("CAPITAL OWNERSHIP AUDIT")
    print("=" * 78)

    print("\n## Potential ownership leaks (capital math outside Layer 19):")
    if findings:
        for f in findings:
            print("  " + f)
    else:
        print("  (none)")

    print("\n## Capital-field WRITES outside Layer 19 (must be none):")
    if consumer_writes:
        for f in consumer_writes:
            print("  " + f)
    else:
        print("  (none)")

    print("\n## Capital-field READS outside Layer 19 (legitimate projection/consumption):")
    for f in consumer_reads:
        print("  " + f)

    print("\n## Layer 19 ownership writes (expected):")
    for f in owner_files:
        print("  " + f)

    print("\n" + "=" * 78)
    print("SUMMARY")
    print("=" * 78)
    print(f"  Ownership leaks:      {len(findings)}")
    print(f"  Consumer writes:      {len(consumer_writes)}")
    print(f"  Consumer reads:       {len(consumer_reads)}")
    print(f"  Layer19 owner writes: {len(owner_files)}")

    ok = len(findings) == 0 and len(consumer_writes) == 0
    print(f"\nRESULT: {'CLEAN' if ok else 'REVIEW REQUIRED'}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(audit())
