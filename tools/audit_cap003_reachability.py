"""CAP-003 reachability audit — trace capital event publishers/consumers and
legacy capital infra references across backend_v2.

Static, stdlib-only. Prints occurrences of each term with file paths so the
audit can classify live-wired vs orphaned legacy capital infrastructure.
"""
from __future__ import annotations

import glob
import os
import sys

ROOT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                    "backend_v2")

TERMS = [
    "capital_orchestrator",
    "CapitalOrchestrator",
    "CAPITAL_ALLOCATED_EVENT",
    "CAPITAL_REJECTED_EVENT",
    "risk_runtime",
    "RiskRuntime",
    "layer8_risk.capital_manager",
    "layer8_risk.position_sizer",
    "capital_manager",
    "position_sizer",
    "risk_runtime",
    "RiskManager",
    "RiskEngine(",
]


def main() -> int:
    hits: dict[str, list[str]] = {t: [] for t in TERMS}
    for path in glob.glob(os.path.join(ROOT, "**", "*.py"), recursive=True):
        rel = os.path.relpath(path, ROOT)
        # Skip test/phase/backup artifacts for the live-wiring view.
        if any(seg in ("tests", "phase1_patches", "qa", "scripts") for seg in rel.split(os.sep)):
            continue
        if ".bak" in rel:
            continue
        try:
            with open(path, "r", encoding="utf-8", errors="ignore") as fh:
                src = fh.read()
        except OSError:
            continue
        for term in TERMS:
            if term in src:
                hits[term].append(rel)

    for term in TERMS:
        print(f"== {term} ({len(hits[term])}) ==")
        for rel in sorted(set(hits[term])):
            print(f"    {rel}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
