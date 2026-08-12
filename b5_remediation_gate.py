from __future__ import annotations

import ast
import json
import subprocess
import sys
from pathlib import Path
from typing import Any


# =============================================================================
# PHASE 2C — B5 REMEDIATION VALIDATION GATE
#
# Purpose
# -------
# Validate the implemented B5 remediation against the approved Option-D
# architecture.
#
# This script is READ-ONLY.
#
# It does NOT:
#   - modify production files
#   - modify tests
#   - modify predictions.json
#   - create commits
#   - create DecisionTrace objects
#   - alter runtime state
#
#
# B5 TARGET LINEAGE
# -----------------
#
# DecisionTrace.trace_id
#        |
#        v
# decision_trace_id
#        |
#        v
# live decision payload
#        |
#        v
# POSITION_OPENED_EVENT
#        |
#        v
# Prediction.decision_trace_id
#        |
#        v
# Outcome.decision_trace_id
#        |
#        v
# LearningDatasetRecord.decision_trace_id
#        |
#        v
# exact DecisionTrace resolution
#
#
# B5 HARD RULES
# -------------
#
# 1. EVEngine is the SOLE DecisionTrace producer.
# 2. DecisionTrace.trace_id is the artifact identity.
# 3. lifecycle_trace_id is NOT a selector.
# 4. decision_trace_id must be explicitly carried.
# 5. Missing reference => INCOMPLETE.
# 6. No timestamp/name/value inference.
# 7. No DecisionTrace reconstruction in Learning.
# 8. Exact artifact resolution only.
# 9. Duplicate events remain governed by B4.
# 10. Identity roles remain distinct.
#
# =============================================================================


REPO_ROOT = Path(__file__).resolve().parent

OUTPUT_FILE = REPO_ROOT / "b5_remediation_gate_output.txt"


# =============================================================================
# Required production files
# =============================================================================

REQUIRED_FILES = [
    "backend_v2/layer19_capital/decision_trace.py",
    "backend_v2/layer19_capital/ev_engine.py",
    "backend_v2/layer19_capital/ev_repository.py",
    "backend_v2/layer9_execution/execution_manager.py",
    "backend_v2/layer10_outcomes/prediction_lifecycle_manager.py",
    "backend_v2/layer10_outcomes/outcome_runtime.py",
    "backend_v2/layer10_outcomes/learning_dataset_builder.py",
]


# =============================================================================
# Forbidden implementation patterns
# =============================================================================

FORBIDDEN_PATTERNS = [
    "DecisionTrace(",
]


FORBIDDEN_INFERENCE_TERMS = [
    "lifecycle_trace_id",
    "candidate_id",
    "opportunity_id",
    "prediction_id",
    "order_id",
]


# =============================================================================
# Test targets
# =============================================================================

TEST_TARGETS = [
    "backend_v2/tests/test_phase2c_b5_entry_contract.py",
    "backend_v2/tests/test_phase2c_b5_learning_consumption.py",
    "backend_v2/tests/test_phase2c_b4_learning_dataset_runtime.py",
]


# =============================================================================
# Helpers
# =============================================================================

def run_command(command: list[str]) -> tuple[int, str]:
    result = subprocess.run(
        command,
        cwd=REPO_ROOT,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="replace",
    )

    return result.returncode, result.stdout


def read_file(relative_path: str) -> str:
    path = REPO_ROOT / relative_path

    if not path.exists():
        return ""

    return path.read_text(
        encoding="utf-8",
        errors="replace",
    )


def line_numbers_containing(
    text: str,
    terms: list[str],
) -> list[tuple[int, str]]:

    results = []

    for number, line in enumerate(text.splitlines(), start=1):
        if any(term in line for term in terms):
            results.append((number, line))

    return results


def parse_python(path: Path) -> tuple[bool, str]:

    try:
        source = path.read_text(
            encoding="utf-8",
            errors="replace",
        )

        ast.parse(source)

        return True, "AST OK"

    except Exception as exc:
        return False, f"AST ERROR: {exc}"


def print_section(title: str) -> None:
    print()
    print("=" * 100)
    print(title)
    print("=" * 100)


# =============================================================================
# 1. Repository integrity
# =============================================================================

def check_required_files(results: list[str]) -> bool:

    print_section("GATE 01 — REQUIRED B5 FILES")

    passed = True

    for relative_path in REQUIRED_FILES:

        path = REPO_ROOT / relative_path

        if path.exists():
            print(f"[PASS] {relative_path}")
            results.append(f"[PASS] REQUIRED FILE: {relative_path}")
        else:
            print(f"[FAIL] {relative_path}")
            results.append(f"[FAIL] REQUIRED FILE MISSING: {relative_path}")
            passed = False

    return passed


# =============================================================================
# 2. Syntax validation
# =============================================================================

def check_python_syntax(results: list[str]) -> bool:

    print_section("GATE 02 — PYTHON SYNTAX")

    passed = True

    for relative_path in REQUIRED_FILES:

        if not relative_path.endswith(".py"):
            continue

        path = REPO_ROOT / relative_path

        if not path.exists():
            continue

        ok, message = parse_python(path)

        if ok:
            print(f"[PASS] {relative_path}: {message}")
            results.append(f"[PASS] SYNTAX: {relative_path}")
        else:
            print(f"[FAIL] {relative_path}: {message}")
            results.append(f"[FAIL] SYNTAX: {relative_path}: {message}")
            passed = False

    return passed


# =============================================================================
# 3. DecisionTrace sole producer
# =============================================================================

def check_decisiontrace_producer(results: list[str]) -> bool:

    print_section("GATE 03 — DECISIONTRACE SOLE PRODUCER")

    production_root = REPO_ROOT / "backend_v2"

    occurrences: list[tuple[str, int, str]] = []

    if production_root.exists():

        for path in production_root.rglob("*.py"):

            try:
                source = path.read_text(
                    encoding="utf-8",
                    errors="replace",
                )
            except Exception:
                continue

            for number, line in enumerate(
                source.splitlines(),
                start=1,
            ):

                if "DecisionTrace(" in line:

                    occurrences.append(
                        (
                            str(path.relative_to(REPO_ROOT)),
                            number,
                            line.strip(),
                        )
                    )

    for path, number, line in occurrences:

        print(
            f"{path}:{number}: {line}"
        )

    producer_files = {
        path
        for path, _, _ in occurrences
        if "ev_engine.py" in path
    }

    non_engine = [
        item
        for item in occurrences
        if "ev_engine.py" not in item[0]
    ]

    if producer_files and not non_engine:

        print("[PASS] EVEngine is the only production constructor.")
        results.append(
            "[PASS] B5-005 — EVEngine remains sole DecisionTrace producer."
        )
        return True

    if not occurrences:

        print("[FAIL] No DecisionTrace constructor found.")
        results.append(
            "[FAIL] B5-005 — DecisionTrace constructor not found."
        )
        return False

    print("[FAIL] Additional production DecisionTrace constructor detected.")

    for item in non_engine:
        results.append(
            f"[FAIL] NON-EV DecisionTrace constructor: {item}"
        )

    return False


# =============================================================================
# 4. Explicit decision_trace_id propagation
# =============================================================================

def check_reference_carrier(results: list[str]) -> bool:

    print_section("GATE 04 — EXPLICIT decision_trace_id CARRIER")

    target_files = [
        "backend_v2/layer9_execution/execution_manager.py",
        "backend_v2/layer10_outcomes/prediction_lifecycle_manager.py",
        "backend_v2/layer10_outcomes/outcome_runtime.py",
        "backend_v2/layer10_outcomes/learning_dataset_builder.py",
    ]

    passed = True

    for relative_path in target_files:

        text = read_file(relative_path)

        if not text:
            print(f"[FAIL] Missing: {relative_path}")
            results.append(
                f"[FAIL] CARRIER FILE MISSING: {relative_path}"
            )
            passed = False
            continue

        if "decision_trace_id" not in text:

            print(
                f"[FAIL] decision_trace_id absent: {relative_path}"
            )

            results.append(
                f"[FAIL] decision_trace_id missing: {relative_path}"
            )

            passed = False
            continue

        matches = line_numbers_containing(
            text,
            ["decision_trace_id"],
        )

        print(
            f"[PASS] {relative_path}: "
            f"{len(matches)} reference occurrence(s)"
        )

        results.append(
            f"[PASS] CARRIER PRESENT: {relative_path}"
        )

    return passed


# =============================================================================
# 5. EVRepository exact resolver
# =============================================================================

def check_ev_resolver(results: list[str]) -> bool:

    print_section("GATE 05 — EXACT DECISIONTRACE RESOLUTION")

    path = REPO_ROOT / (
        "backend_v2/layer19_capital/ev_repository.py"
    )

    if not path.exists():

        print("[FAIL] EVRepository missing.")
        results.append(
            "[FAIL] EVRepository missing."
        )

        return False

    source = path.read_text(
        encoding="utf-8",
        errors="replace",
    )

    required_terms = [
        "get_decision_trace",
        "decision_trace_id",
        "trace_id",
    ]

    passed = True

    for term in required_terms:

        if term in source:

            print(f"[PASS] EVRepository contains: {term}")
            results.append(
                f"[PASS] EV RESOLVER TERM: {term}"
            )

        else:

            print(f"[FAIL] EVRepository missing: {term}")
            results.append(
                f"[FAIL] EV RESOLVER TERM MISSING: {term}"
            )

            passed = False

    # Explicitly reject lifecycle-based resolution.

    resolver_start = source.find(
        "def get_decision_trace"
    )

    if resolver_start >= 0:

        resolver_body = source[resolver_start:]

        if "lifecycle_trace_id" in resolver_body:

            print(
                "[FAIL] Resolver appears to use lifecycle_trace_id."
            )

            results.append(
                "[FAIL] B5-003 — lifecycle_trace_id used in resolver."
            )

            passed = False

        else:

            print(
                "[PASS] Resolver does not use lifecycle_trace_id."
            )

            results.append(
                "[PASS] B5-003 — lifecycle_trace_id is not selector."
            )

    return passed


# =============================================================================
# 6. Learning reconstruction guard
# =============================================================================

def check_learning_reconstruction(results: list[str]) -> bool:

    print_section("GATE 06 — LEARNING MUST NOT RECONSTRUCT DECISIONTRACE")

    learning_files = [
        "backend_v2/layer10_outcomes/learning_dataset_builder.py",
        "backend_v2/layer10_outcomes/outcome_runtime.py",
    ]

    passed = True

    for relative_path in learning_files:

        text = read_file(relative_path)

        if not text:
            continue

        if "DecisionTrace(" in text:

            print(
                f"[FAIL] DecisionTrace construction found: {relative_path}"
            )

            results.append(
                f"[FAIL] B5-006 — Learning reconstructs DecisionTrace: "
                f"{relative_path}"
            )

            passed = False

        else:

            print(
                f"[PASS] No DecisionTrace construction: {relative_path}"
            )

            results.append(
                f"[PASS] NO RECONSTRUCTION: {relative_path}"
            )

    return passed


# =============================================================================
# 7. Missing-reference handling
# =============================================================================

def check_incomplete_handling(results: list[str]) -> bool:

    print_section("GATE 07 — MISSING REFERENCE HANDLING")

    path = REPO_ROOT / (
        "backend_v2/layer10_outcomes/learning_dataset_builder.py"
    )

    if not path.exists():

        results.append(
            "[FAIL] LearningDatasetBuilder missing."
        )

        return False

    source = path.read_text(
        encoding="utf-8",
        errors="replace",
    )

    required_terms = [
        'decision_reference = "INCOMPLETE"',
        "decision_trace_id",
    ]

    passed = True

    for term in required_terms:

        if term in source:

            print(f"[PASS] {term}")

            results.append(
                f"[PASS] INCOMPLETE HANDLING: {term}"
            )

        else:

            print(f"[FAIL] {term}")

            results.append(
                f"[FAIL] INCOMPLETE HANDLING MISSING: {term}"
            )

            passed = False

    return passed


# =============================================================================
# 8. Identity separation
# =============================================================================

def check_identity_separation(results: list[str]) -> bool:

    print_section("GATE 08 — IDENTITY SEPARATION")

    target_files = [
        "backend_v2/layer9_execution/execution_manager.py",
        "backend_v2/layer10_outcomes/prediction_lifecycle_manager.py",
        "backend_v2/layer10_outcomes/learning_dataset_builder.py",
    ]

    required_identities = [
        "decision_trace_id",
        "trace_id",
        "execution_identity",
        "prediction_id",
    ]

    passed = True

    for relative_path in target_files:

        text = read_file(relative_path)

        if not text:
            continue

        missing = [
            identity
            for identity in required_identities
            if identity not in text
        ]

        if missing:

            print(
                f"[WARN] {relative_path}: missing {missing}"
            )

            results.append(
                f"[WARN] IDENTITY COVERAGE {relative_path}: {missing}"
            )

        else:

            print(
                f"[PASS] {relative_path}: identity fields visible"
            )

            results.append(
                f"[PASS] IDENTITY COVERAGE: {relative_path}"
            )

    return passed


# =============================================================================
# 9. B5 test discovery
# =============================================================================

def check_test_files(results: list[str]) -> bool:

    print_section("GATE 09 — B5 TEST COVERAGE")

    passed = True

    for relative_path in TEST_TARGETS:

        path = REPO_ROOT / relative_path

        if path.exists():

            print(f"[PASS] {relative_path}")
            results.append(
                f"[PASS] TEST FILE: {relative_path}"
            )

        else:

            print(f"[WARN] {relative_path} not found")
            results.append(
                f"[WARN] TEST FILE NOT FOUND: {relative_path}"
            )

    return passed


# =============================================================================
# 10. Execute B5 test suite
# =============================================================================

def run_b5_tests(results: list[str]) -> bool:

    print_section("GATE 10 — EXECUTE B5 TEST SUITE")

    existing_tests = [
        str(REPO_ROOT / test)
        for test in TEST_TARGETS
        if (REPO_ROOT / test).exists()
    ]

    if not existing_tests:

        print("[FAIL] No B5 test files found.")
        results.append(
            "[FAIL] B5 test suite unavailable."
        )

        return False

    command = [
        sys.executable,
        "-m",
        "pytest",
        "-q",
        *existing_tests,
    ]

    print(
        "Running:\n"
        + " ".join(command)
    )

    return_code, output = run_command(command)

    print(output)

    results.append(
        f"PYTEST EXIT CODE: {return_code}"
    )

    if return_code == 0:

        print("[PASS] B5 test suite passed.")
        results.append(
            "[PASS] B5 TEST SUITE"
        )

        return True

    print("[FAIL] B5 test suite failed.")
    results.append(
        "[FAIL] B5 TEST SUITE"
    )

    return False


# =============================================================================
# 11. Git state
# =============================================================================

def capture_git_state(results: list[str]) -> None:

    print_section("GATE 11 — GIT STATE")

    commands = [
        ["git", "status", "--short"],
        ["git", "diff", "--stat"],
        ["git", "log", "-10", "--oneline"],
    ]

    for command in commands:

        return_code, output = run_command(command)

        print(
            "$ " + " ".join(command)
        )

        print(output)

        results.append(
            "\n$ " + " ".join(command)
            + f"\nEXIT={return_code}\n"
            + output
        )


# =============================================================================
# 12. Final B5 decision
# =============================================================================

def final_gate(results: list[str]) -> int:

    print_section("FINAL B5 REMEDIATION GATE")

    failures = [
        result
        for result in results
        if result.startswith("[FAIL]")
    ]

    warnings = [
        result
        for result in results
        if result.startswith("[WARN]")
    ]

    print(
        f"Failures : {len(failures)}"
    )

    print(
        f"Warnings : {len(warnings)}"
    )

    if failures:

        print()
        print("B5 STATUS: FAIL")
        print()
        print(
            "Production implementation must NOT be declared complete."
        )

        print()
        print("Failures:")

        for failure in failures:
            print(f"  {failure}")

        return 1

    if warnings:

        print()
        print("B5 STATUS: CONDITIONAL")
        print(
            "No hard gate failed, but warnings require review."
        )

        return 2

    print()
    print("B5 STATUS: PASS")
    print()
    print(
        "The implemented B5 Option-D contract passed all automated gates."
    )

    return 0


# =============================================================================
# Main
# =============================================================================

def main() -> int:

    print("=" * 100)
    print("PHASE 2C — B5 REMEDIATION VALIDATION GATE")
    print("=" * 100)

    print()
    print(f"Repository : {REPO_ROOT}")
    print(f"Output     : {OUTPUT_FILE}")
    print()
    print(
        "MODE: READ-ONLY"
    )

    results: list[str] = []

    check_required_files(results)

    check_python_syntax(results)

    check_decisiontrace_producer(results)

    check_reference_carrier(results)

    check_ev_resolver(results)

    check_learning_reconstruction(results)

    check_incomplete_handling(results)

    check_identity_separation(results)

    check_test_files(results)

    run_b5_tests(results)

    capture_git_state(results)

    exit_code = final_gate(results)

    OUTPUT_FILE.write_text(
        "\n".join(results),
        encoding="utf-8",
    )

    print()
    print("=" * 100)
    print("B5 REMEDIATION VALIDATION COMPLETE")
    print("=" * 100)
    print()
    print(
        f"Audit output: {OUTPUT_FILE}"
    )
    print(
        f"Exit code   : {exit_code}"
    )

    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())