"""CAP-003 context-line audit — print lines containing capital/legacy references
from the specific live DI / lifecycle files so the audit can classify whether
they bind to Layer 19 (canonical) or to a legacy Layer 8 path.

This supports PHASE2B4 STEP 2 / STEP 10: proving which DI bindings are live
before any deprecation, without modifying code.
"""
from __future__ import annotations

import os
import sys

ROOT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                    "backend_v2")

TARGETS = [
    "core/dependencies.py",
    "core/lifecycle.py",
    "core/application.py",
    "layer2_runtime/scheduler_runtime.py",
    "layer8_risk/risk_runtime.py",
    "layer19_capital/capital_orchestrator.py",
    "layer19_capital/__init__.py",
    "services/opportunities_service.py",
]

# Substrings that indicate a capital / risk / position-size binding decision.
KEYS = [
    "capital_manager",
    "CapitalManager",
    "capital_orchestrator",
    "CapitalOrchestrator",
    "position_sizer",
    "PositionSizer",
    "risk_runtime",
    "RiskRuntime",
    "risk_manager",
    "RiskManager",
    "capital_engine",
    "CapitalEngine",
    "capital_allocator",
    "CapitalAllocator",
    "capital_competition",
    "CapitalCompetition",
]


def main() -> int:
    for rel in TARGETS:
        path = os.path.join(ROOT, rel)
        if not os.path.exists(path):
            print(f"=== {rel}   [MISSING]")
            continue
        with open(path, "r", encoding="utf-8", errors="ignore") as fh:
            lines = fh.read().splitlines()
        print(f"=== {rel}  ({len(lines)} lines)")
        for idx, line in enumerate(lines, start=1):
            if any(k in line for k in KEYS):
                print(f"    {idx}: {line.strip()[:160]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

