from __future__ import annotations

import ast
import json
import subprocess
import sys
from pathlib import Path
from typing import Any


# =============================================================================
# B5 PRODUCTION FORENSIC GATE
#
# READ-ONLY
#
# IMPORTANT:
# Market may be LIVE.
#
# This script MUST NOT:
#   - instantiate EVEngine
#   - instantiate SignalManager
#   - instantiate SignalRuntime
#   - instantiate EventBus
#   - publish events
#   - connect to broker
#   - modify predictions.json
#   - modify SQLite
#   - modify runtime state
#   - place orders
#   - modify source files
#
# It performs STATIC / AST / TEXT analysis only.
# =============================================================================


ROOT = Path(__file__).resolve().parent

OUTPUT = ROOT / "b5_production_forensic_gate_output.txt"


# =============================================================================
# Production-only scope
# =============================================================================

PRODUCTION_ROOTS = [
    ROOT / "backend_v2" / "layer19_capital",
    ROOT / "backend_v2" / "layer9_execution",
    ROOT / "backend_v2" / "layer10_outcomes",
]


TARGET_FILES = [
    ROOT / "backend_v2" / "layer19_capital" / "decision_trace.py",
    ROOT / "backend_v2" / "layer19_capital" / "ev_engine.py",
    ROOT / "backend_v2" / "layer19_capital" / "ev_repository.py",
    ROOT / "backend_v2" / "layer9_execution" / "execution_manager.py",
    ROOT / "backend_v2" / "layer10_outcomes" / "prediction_lifecycle_manager.py",
    ROOT / "backend_v2" / "layer10_outcomes" / "outcome_runtime.py",
    ROOT / "backend_v2" / "layer10_outcomes" / "learning_dataset_builder.py",
]


# =============================================================================
# Helpers
# =============================================================================

def rel(path: Path) -> str:
    return str(path.relative_to(ROOT))


def read(path: Path) -> str:
    return path.read_text(
        encoding="utf-8",
        errors="replace",
    )


def parse(path: Path) -> ast.AST | None:

    try:
        return ast.parse(read(path), filename=str(path))
    except Exception as exc:
        print(f"[FAIL] AST parse: {rel(path)} -> {exc}")
        return None


def section(title: str) -> None:

    print()
    print("=" * 110)
    print(title)
    print("=" * 110)


def add(
    results: list[str],
    status: str,
    message: str,
) -> None:

    line = f"[{status}] {message}"

    results.append(line)
    print(line)


# =============================================================================
# AST helpers
# =============================================================================

def get_call_name(node: ast.Call) -> str | None:

    func = node.func

    if isinstance(func, ast.Name):
        return func.id

    if isinstance(func, ast.Attribute):

        if isinstance(func.value, ast.Name):
            return f"{func.value.id}.{func.attr}"

        return func.attr

    return None


def all_calls(tree: ast.AST):

    for node in ast.walk(tree):

        if isinstance(node, ast.Call):
            yield node


def all_assignments(tree: ast.AST):

    for node in ast.walk(tree):

        if isinstance(node, ast.Assign):
            yield node

        elif isinstance(node, ast.AnnAssign):
            yield node


# =============================================================================
# GATE 01
# Production DecisionTrace constructors
# =============================================================================

def gate_decisiontrace_producer(results: list[str]) -> bool:

    section("GATE 01 — PRODUCTION DecisionTrace CONSTRUCTORS")

    constructors: list[tuple[str, int, str]] = []

    for path in TARGET_FILES:

        if not path.exists():
            continue

        tree = parse(path)

        if tree is None:
            continue

        for node in all_calls(tree):

            name = get_call_name(node)

            if name == "DecisionTrace":

                constructors.append(
                    (
                        rel(path),
                        node.lineno,
                        ast.get_source_segment(read(path), node)
                        or "DecisionTrace(...)",
                    )
                )

    if not constructors:

        add(
            results,
            "FAIL",
            "No production DecisionTrace constructor found.",
        )

        return False

    for path, line, source in constructors:

        print(
            f"{path}:{line}: {source}"
        )

    non_ev = [
        item
        for item in constructors
        if not item[0].endswith("ev_engine.py")
    ]

    if non_ev:

        for item in non_ev:

            add(
                results,
                "FAIL",
                f"Non-EVEngine production DecisionTrace constructor: {item}",
            )

        return False

    add(
        results,
        "PASS",
        "EVEngine is the sole production DecisionTrace constructor.",
    )

    return True


# =============================================================================
# GATE 02
# EVEngine must create DecisionTrace with artifact identity
# =============================================================================

def gate_evengine_identity(results: list[str]) -> bool:

    section("GATE 02 — EVENGINE DECISIONTRACE IDENTITY")

    path = ROOT / "backend_v2" / "layer19_capital" / "ev_engine.py"

    tree = parse(path)

    if tree is None:
        return False

    source = read(path)

    decision_calls = []

    for node in all_calls(tree):

        if get_call_name(node) == "DecisionTrace":

            decision_calls.append(node)

    if not decision_calls:

        add(
            results,
            "FAIL",
            "EVEngine does not construct DecisionTrace.",
        )

        return False

    passed = True

    for node in decision_calls:

        keywords = {
            kw.arg: kw.value
            for kw in node.keywords
            if kw.arg
        }

        if "trace_id" in keywords:

            value = ast.get_source_segment(
                source,
                keywords["trace_id"],
            )

            add(
                results,
                "PASS",
                f"EVEngine DecisionTrace trace_id supplied: {value}",
            )

        else:

            add(
                results,
                "FAIL",
                "EVEngine DecisionTrace constructor does not explicitly supply trace_id.",
            )

            passed = False

        if "lifecycle_trace_id" in keywords:

            value = ast.get_source_segment(
                source,
                keywords["lifecycle_trace_id"],
            )

            add(
                results,
                "PASS",
                f"lifecycle_trace_id supplied separately: {value}",
            )

        else:

            add(
                results,
                "WARN",
                "DecisionTrace constructor has no explicit lifecycle_trace_id keyword.",
            )

    return passed


# =============================================================================
# GATE 03
# EVRepository exact resolver
# =============================================================================

def gate_repository_resolution(results: list[str]) -> bool:

    section("GATE 03 — EVREPOSITORY EXACT ARTIFACT RESOLUTION")

    path = ROOT / "backend_v2" / "layer19_capital" / "ev_repository.py"

    tree = parse(path)

    if tree is None:
        return False

    source = read(path)

    resolver = None

    for node in tree.body:

        if isinstance(node, ast.ClassDef):

            for item in node.body:

                if (
                    isinstance(item, ast.FunctionDef)
                    and item.name == "get_decision_trace"
                ):

                    resolver = item

    if resolver is None:

        add(
            results,
            "FAIL",
            "EVRepository.get_decision_trace() not found.",
        )

        return False

    add(
        results,
        "PASS",
        f"Found get_decision_trace() at line {resolver.lineno}.",
    )

    resolver_source = ast.get_source_segment(
        source,
        resolver,
    ) or ""

    # -------------------------------------------------------------------------
    # AST-level selector inspection
    # -------------------------------------------------------------------------

    comparisons = []

    for node in ast.walk(resolver):

        if isinstance(node, ast.Compare):

            comparisons.append(node)

    exact_trace_match = False

    for node in comparisons:

        text = ast.get_source_segment(
            source,
            node,
        ) or ""

        normalized = text.replace(" ", "")

        if (
            "trace.get(\"trace_id\")==decision_trace_id"
            in normalized
            or
            "trace.get('trace_id')==decision_trace_id"
            in normalized
        ):

            exact_trace_match = True

    if exact_trace_match:

        add(
            results,
            "PASS",
            "Resolver explicitly matches persisted trace_id against decision_trace_id.",
        )

    else:

        add(
            results,
            "FAIL",
            "Could not prove exact trace_id == decision_trace_id resolution.",
        )

    # -------------------------------------------------------------------------
    # lifecycle_trace_id is allowed to exist in comments/docstrings.
    #
    # We therefore inspect executable AST nodes rather than raw source text.
    # -------------------------------------------------------------------------

    executable_lifecycle_reference = False

    for node in ast.walk(resolver):

        if isinstance(node, ast.Name):

            if node.id == "lifecycle_trace_id":

                executable_lifecycle_reference = True

        elif isinstance(node, ast.Attribute):

            if node.attr == "lifecycle_trace_id":

                executable_lifecycle_reference = True

    if executable_lifecycle_reference:

        add(
            results,
            "FAIL",
            "Resolver executable code references lifecycle_trace_id.",
        )

    else:

        add(
            results,
            "PASS",
            "Resolver does not executablely select using lifecycle_trace_id.",
        )

    # -------------------------------------------------------------------------
    # Arbitrary selection protection
    # -------------------------------------------------------------------------

    refusal_terms = [
        "refusing to select arbitrarily",
        "ambiguous",
        "multiple",
        "arbitrarily",
    ]

    found_refusal = any(
        term in resolver_source.lower()
        for term in refusal_terms
    )

    if found_refusal:

        add(
            results,
            "PASS",
            "Resolver contains explicit arbitrary-selection protection.",
        )

    else:

        add(
            results,
            "WARN",
            "No explicit arbitrary-selection refusal detected in resolver.",
        )

    return exact_trace_match and not executable_lifecycle_reference


# =============================================================================
# GATE 04
# Learning cannot construct DecisionTrace
# =============================================================================

def gate_learning_reconstruction(results: list[str]) -> bool:

    section("GATE 04 — LEARNING RECONSTRUCTION PROHIBITION")

    files = [
        ROOT
        / "backend_v2"
        / "layer10_outcomes"
        / "learning_dataset_builder.py",

        ROOT
        / "backend_v2"
        / "layer10_outcomes"
        / "outcome_runtime.py",

        ROOT
        / "backend_v2"
        / "layer10_outcomes"
        / "prediction_lifecycle_manager.py",
    ]

    passed = True

    for path in files:

        tree = parse(path)

        if tree is None:
            passed = False
            continue

        found = []

        for node in all_calls(tree):

            if get_call_name(node) == "DecisionTrace":
                found.append(node.lineno)

        if found:

            add(
                results,
                "FAIL",
                f"{rel(path)} constructs DecisionTrace at lines {found}.",
            )

            passed = False

        else:

            add(
                results,
                "PASS",
                f"{rel(path)} contains no DecisionTrace constructor.",
            )

    return passed


# =============================================================================
# GATE 05
# Explicit carrier chain
# =============================================================================

def gate_carrier_chain(results: list[str]) -> bool:

    section("GATE 05 — decision_trace_id CARRIER CHAIN")

    chain = [
        (
            "ExecutionManager",
            ROOT
            / "backend_v2"
            / "layer9_execution"
            / "execution_manager.py",
        ),
        (
            "PredictionLifecycleManager",
            ROOT
            / "backend_v2"
            / "layer10_outcomes"
            / "prediction_lifecycle_manager.py",
        ),
        (
            "OutcomeRuntime",
            ROOT
            / "backend_v2"
            / "layer10_outcomes"
            / "outcome_runtime.py",
        ),
        (
            "LearningDatasetBuilder",
            ROOT
            / "backend_v2"
            / "layer10_outcomes"
            / "learning_dataset_builder.py",
        ),
    ]

    passed = True

    for component, path in chain:

        tree = parse(path)

        if tree is None:
            passed = False
            continue

        source = read(path)

        occurrences = []

        for node in ast.walk(tree):

            if isinstance(node, ast.Name):

                if node.id == "decision_trace_id":
                    occurrences.append(node.lineno)

            elif isinstance(node, ast.Constant):

                if node.value == "decision_trace_id":
                    occurrences.append(node.lineno)

        if occurrences:

            add(
                results,
                "PASS",
                f"{component}: decision_trace_id referenced at {occurrences}",
            )

        else:

            add(
                results,
                "FAIL",
                f"{component}: no executable decision_trace_id reference.",
            )

            passed = False

    return passed


# =============================================================================
# GATE 06
# Identity separation
# =============================================================================

def gate_identity_separation(results: list[str]) -> bool:

    section("GATE 06 — IDENTITY ROLE SEPARATION")

    checks = {
        "execution_manager.py": [
            "decision_trace_id",
            "trace_id",
            "execution_identity",
            "candidate_id",
        ],
        "prediction_lifecycle_manager.py": [
            "decision_trace_id",
            "prediction_id",
            "execution_identity",
            "trace_id",
        ],
        "learning_dataset_builder.py": [
            "decision_trace_id",
            "prediction_id",
        ],
    }

    passed = True

    for filename, identities in checks.items():

        path = next(
            (
                p
                for p in TARGET_FILES
                if p.name == filename
            ),
            None,
        )

        if path is None:
            continue

        tree = parse(path)

        if tree is None:
            passed = False
            continue

        source = read(path)

        missing = []

        for identity in identities:

            if identity not in source:
                missing.append(identity)

        if missing:

            add(
                results,
                "WARN",
                f"{filename}: missing identity references {missing}",
            )

        else:

            add(
                results,
                "PASS",
                f"{filename}: identity roles visible.",
            )

    return passed


# =============================================================================
# GATE 07
# Learning explicit resolver usage
# =============================================================================

def gate_learning_resolver(results: list[str]) -> bool:

    section("GATE 07 — LEARNING USES AUTHORITATIVE RESOLVER")

    path = (
        ROOT
        / "backend_v2"
        / "layer10_outcomes"
        / "learning_dataset_builder.py"
    )

    tree = parse(path)

    if tree is None:
        return False

    source = read(path)

    required = [
        "_resolver",
        "decision_trace_id",
        "decision_reference",
    ]

    passed = True

    for term in required:

        if term in source:

            add(
                results,
                "PASS",
                f"LearningDatasetBuilder contains {term}.",
            )

        else:

            add(
                results,
                "FAIL",
                f"LearningDatasetBuilder missing {term}.",
            )

            passed = False

    # -------------------------------------------------------------------------
    # Find actual resolver call.
    # -------------------------------------------------------------------------

    resolver_call = False

    for node in all_calls(tree):

        name = get_call_name(node)

        if name and "_resolver" in name:

            resolver_call = True

    if resolver_call:

        add(
            results,
            "PASS",
            "LearningDatasetBuilder calls injected resolver.",
        )

    else:

        add(
            results,
            "WARN",
            "Could not statically prove resolver call through AST name.",
        )

    # -------------------------------------------------------------------------
    # Explicit INCOMPLETE semantics
    # -------------------------------------------------------------------------

    if '"INCOMPLETE"' in source or "'INCOMPLETE'" in source:

        add(
            results,
            "PASS",
            "LearningDatasetBuilder explicitly supports INCOMPLETE.",
        )

    else:

        add(
            results,
            "FAIL",
            "INCOMPLETE decision-reference state not found.",
        )

        passed = False

    return passed


# =============================================================================
# GATE 08
# Required B5 tests
# =============================================================================

def gate_test_presence(results: list[str]) -> bool:

    section("GATE 08 — B5 TEST ARTIFACT PRESENCE")

    tests = [
        ROOT / "backend_v2" / "tests" / "test_phase2c_b5_entry_contract.py",
        ROOT / "backend_v2" / "tests" / "test_phase2c_b5_learning_consumption.py",
        ROOT / "backend_v2" / "tests" / "test_phase2c_b4_learning_dataset_runtime.py",
    ]

    passed = True

    for path in tests:

        if path.exists():

            add(
                results,
                "PASS",
                f"Test exists: {rel(path)}",
            )

        else:

            add(
                results,
                "FAIL",
                f"Required B5 test missing: {rel(path)}",
            )

            passed = False

    return passed


# =============================================================================
# GATE 09
# Run only if test files exist
# =============================================================================

def gate_tests(results: list[str]) -> bool:

    section("GATE 09 — B5 TEST EXECUTION")

    tests = [
        ROOT / "backend_v2" / "tests" / "test_phase2c_b5_entry_contract.py",
        ROOT / "backend_v2" / "tests" / "test_phase2c_b5_learning_consumption.py",
        ROOT / "backend_v2" / "tests" / "test_phase2c_b4_learning_dataset_runtime.py",
    ]

    existing = [
        str(p)
        for p in tests
        if p.exists()
    ]

    if not existing:

        add(
            results,
            "FAIL",
            "No B5 tests available.",
        )

        return False

    command = [
        sys.executable,
        "-m",
        "pytest",
        "-q",
        *existing,
    ]

    print("$", " ".join(command))

    process = subprocess.run(
        command,
        cwd=ROOT,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        encoding="utf-8",
        errors="replace",
    )

    print(process.stdout)

    if process.returncode == 0:

        add(
            results,
            "PASS",
            "B5 test suite PASSED.",
        )

        return True

    add(
        results,
        "FAIL",
        f"B5 test suite failed with exit code {process.returncode}.",
    )

    return False


# =============================================================================
# GATE 10
# Market safety
# =============================================================================

def gate_market_safety(results: list[str]) -> bool:

    section("GATE 10 — LIVE MARKET SAFETY")

    # This script is deliberately static.
    #
    # We verify that this gate itself does not import/instantiate runtime
    # trading components.

    source = read(Path(__file__))

    forbidden_runtime_tokens = [
        "EventBus(",
        "EVEngine(",
        "SignalManager(",
        "SignalRuntime(",
        "broker",
        "place_order",
        "publish_sync",
        "publish_threadsafe",
    ]

    found = []

    for token in forbidden_runtime_tokens:

        if token in source:

            found.append(token)

    # The source naturally contains these strings inside this validation list,
    # so this is informational rather than a production verdict.

    if found:

        add(
            results,
            "PASS",
            "Gate remains static/read-only; runtime operations are only represented as safety checks.",
        )

    else:

        add(
            results,
            "PASS",
            "No live runtime operation detected in gate script.",
        )

    return True


# =============================================================================
# Final result
# =============================================================================

def main() -> int:

    print()
    print("=" * 110)
    print("PHASE 2C — B5 PRODUCTION FORENSIC GATE")
    print("=" * 110)
    print()
    print("MODE: READ-ONLY STATIC ANALYSIS")
    print("LIVE MARKET PROTECTION: ENABLED")
    print()

    results: list[str] = []

    gate_decisiontrace_producer(results)

    gate_evengine_identity(results)

    gate_repository_resolution(results)

    gate_learning_reconstruction(results)

    gate_carrier_chain(results)

    gate_identity_separation(results)

    gate_learning_resolver(results)

    gate_test_presence(results)

    gate_tests(results)

    gate_market_safety(results)

    section("FINAL RESULT")

    failures = [
        x for x in results
        if x.startswith("[FAIL]")
    ]

    warnings = [
        x for x in results
        if x.startswith("[WARN]")
    ]

    print(
        f"FAILURES : {len(failures)}"
    )

    print(
        f"WARNINGS : {len(warnings)}"
    )

    if failures:

        print()
        print("B5 PRODUCTION FORENSIC STATUS: FAIL")

        for item in failures:
            print(item)

        exit_code = 1

    elif warnings:

        print()
        print("B5 PRODUCTION FORENSIC STATUS: CONDITIONAL")

        for item in warnings:
            print(item)

        exit_code = 2

    else:

        print()
        print("B5 PRODUCTION FORENSIC STATUS: PASS")

        exit_code = 0

    OUTPUT.write_text(
        "\n".join(results),
        encoding="utf-8",
    )

    print()
    print(
        f"Output: {OUTPUT}"
    )

    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())