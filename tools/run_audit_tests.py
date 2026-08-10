"""Phase 2B.4 audit test runner.

Runs pytest programmatically and prints a clean, terminal-friendly summary
instead of relying on garbled redirected console output.

Run:  python tools/run_audit_tests.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]

# Targets that are most relevant to the current CAP-003 / Phase 2A-2B work.
FOCUS_SUITES = [
    "backend_v2/tests/test_layer19_capital.py",
    "backend_v2/tests/test_layer8_risk.py",
    "backend_v2/tests/test_phase2b4_cap003_enforcement.py" if (ROOT / "backend_v2/tests/test_phase2b4_cap003_enforcement.py").exists() else None,
    "governance/tests/test_phase2a2_decision_validators.py",
    "governance/tests/test_phase2b4_cap003_enforcement.py",
]

# Known broken collection errors (reference removed `archive` legacy package)
IGNORE = [
    "backend_v2/tests/test_application_lifecycle.py",
    "backend_v2/tests/test_shutdown_lifecycle.py",
]


def runner(cli_args: list[str]) -> int:
    collected: list[str] = []
    for path in cli_args:
        p = ROOT / path
        if p.is_file():
            collected.append(str(p))
    if not collected:
        print("No focus test files found; running full backend_v2 suite.")
        collected = [str(ROOT / "backend_v2/tests")]
    args = ["-q", "-p", "no:cacheprovider", "--tb=short", *collected]
    # inject ignores
    for ign in IGNORE:
        args.append("--ignore=" + str(ROOT / ign))
    print(f">> pytest { ' '.join(args) }")
    code = pytest.main(args)
    print(f"\n>> exit code: {code}")
    return code


def run_full() -> int:
    """Run the entire backend_v2 tests plus governance tests, excluding known
    broken legacy-`archive` collection files."""
    args = [
        "-q", "-p", "no:cacheprovider", "--tb=short",
        str(ROOT / "backend_v2/tests"),
        str(ROOT / "governance/tests"),
    ]
    for ign in IGNORE:
        args.append("--ignore=" + str(ROOT / ign))
    print(f">> pytest { ' '.join(args) }")
    code = pytest.main(args)
    print(f"\n>> full-suite exit code: {code}")
    return code


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--full":
        raise SystemExit(run_full())
    targets = sys.argv[1:] or [
        "backend_v2/tests/test_layer19_capital.py",
        "backend_v2/tests/test_layer8_risk.py",
        "governance/tests/test_phase2a2_decision_validators.py",
        "governance/tests/test_phase2b4_cap003_enforcement.py",
    ]
    raise SystemExit(runner(targets))

