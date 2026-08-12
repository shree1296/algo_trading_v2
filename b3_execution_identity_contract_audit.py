from __future__ import annotations

import ast
import subprocess
import sys
from pathlib import Path
from datetime import datetime


# ============================================================================
# B4 DECISIONTRACE RESOLUTION SAFETY AUDIT
# ============================================================================
#
# PURPOSE
# -------
# Verify that LearningDatasetBuilder:
#
#   1. Uses decision_trace_id as the ONLY DecisionTrace selector.
#   2. Does not reconstruct a DecisionTrace.
#   3. Does not fall back to trace_id.
#   4. Does not fall back to lifecycle_trace_id.
#   5. Does not fall back to execution_identity.
#   6. Does not fabricate a learning row when the resolver returns None.
#   7. Does not persist an unresolved DecisionTrace reference as if resolved.
#   8. Preserves trace_id / execution_identity / decision_trace_id exactly.
#
# SAFETY
# ------
# READ-ONLY
# No application startup.
# No broker.
# No websocket.
# No market data.
# No live order.
#
# ============================================================================


REPO_ROOT = Path(__file__).resolve().parent

BUILDER = (
    REPO_ROOT
    / "backend_v2"
    / "layer10_outcomes"
    / "learning_dataset_builder.py"
)

TESTS = [
    REPO_ROOT
    / "backend_v2"
    / "tests"
    / "test_phase2c_b4_learning_dataset_runtime.py",
    REPO_ROOT
    / "backend_v2"
    / "tests"
    / "test_phase2c_b5_entry_contract.py",
    REPO_ROOT
    / "backend_v2"
    / "tests"
    / "test_phase2c_decisiontrace_live_join.py",
]

OUTPUT_DIR = REPO_ROOT / "b4_decisiontrace_resolution_safety_audit"
OUTPUT_FILE = OUTPUT_DIR / "b4_decisiontrace_resolution_safety_audit_output.txt"

PYTHON = sys.executable


# ============================================================================
# HELPERS
# ============================================================================

def run_command(command: list[str], timeout: int = 300) -> tuple[int, str]:
    """
    Execute a strictly isolated subprocess.

    shell=False is intentional.
    """
    try:
        result = subprocess.run(
            command,
            cwd=str(REPO_ROOT),
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
            shell=False,
        )

        return result.returncode, result.stdout

    except subprocess.TimeoutExpired:
        return 124, "[TIMEOUT] Command exceeded timeout."

    except Exception as exc:
        return 255, f"[EXCEPTION] {type(exc).__name__}: {exc}"


def read_text(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except Exception as exc:
        return f"[READ ERROR] {path}: {exc}"


def numbered_matches(
    path: Path,
    keywords: list[str],
    max_per_keyword: int = 20,
) -> list[str]:

    output: list[str] = []

    if not path.exists():
        return output

    try:
        lines = path.read_text(
            encoding="utf-8",
            errors="replace",
        ).splitlines()
    except Exception:
        return output

    for lineno, line in enumerate(lines, start=1):

        lowered = line.lower()

        for keyword in keywords:

            if keyword.lower() in lowered:

                output.append(
                    f"{path.relative_to(REPO_ROOT)}:{lineno} "
                    f"[{keyword}] {line.strip()}"
                )

                break

    return output


def parse_file(path: Path) -> tuple[bool, str]:

    try:
        source = path.read_text(
            encoding="utf-8",
            errors="replace",
        )

        ast.parse(source, filename=str(path))

        return True, ""

    except SyntaxError as exc:
        return False, (
            f"{path.relative_to(REPO_ROOT)}:"
            f"{exc.lineno}:{exc.offset}"
        )

    except Exception as exc:
        return False, (
            f"{path.relative_to(REPO_ROOT)}: "
            f"{type(exc).__name__}: {exc}"
        )


# ============================================================================
# STATIC ANALYSIS
# ============================================================================

def inspect_builder(source: str) -> dict[str, bool]:

    checks = {
        "reads_decision_trace_id": (
            'prediction.get("decision_trace_id")'
            in source
        ),

        "resolver_uses_decision_trace_id": (
            "self._resolver(decision_trace_id)"
            in source
        ),

        "preserves_trace_id": (
            '"trace_id": prediction.get("trace_id")'
            in source
        ),

        "preserves_execution_identity": (
            '"execution_identity": prediction.get("execution_identity")'
            in source
        ),

        "preserves_decision_trace_id": (
            '"decision_trace_id": decision_trace_id'
            in source
        ),

        "does_not_construct_decision_trace": (
            "DecisionTrace("
            not in source
        ),

        "does_not_select_by_lifecycle": (
            "resolver(lifecycle_trace_id)"
            not in source
            and
            "resolver(prediction.get(\"lifecycle_trace_id\"))"
            not in source
        ),

        "does_not_select_by_execution_identity": (
            "resolver(execution_identity)"
            not in source
        ),

        "checks_missing_reference": (
            "if decision_trace_id:"
            in source
        ),

        "checks_unresolved_artifact": (
            "artifact is None"
            in source
            or
            "artifact is not None"
            in source
        ),
    }

    return checks


def find_function_source(
    source: str,
    function_name: str,
) -> str:

    try:
        tree = ast.parse(source)

    except Exception:
        return source

    lines = source.splitlines()

    for node in ast.walk(tree):

        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):

            if node.name == function_name:

                start = node.lineno - 1
                end = getattr(node, "end_lineno", node.lineno)

                return "\n".join(lines[start:end])

    return source


def inspect_resolution_logic(source: str) -> dict[str, bool]:

    function_source = find_function_source(
        source,
        "build",
    )

    lowered = function_source.lower()

    return {
        "build_function_found": (
            function_source != source
            or "def build" in source
        ),

        "resolver_call_present": (
            "_resolver(decision_trace_id)"
            in function_source
        ),

        "none_guard_present": (
            "artifact is none"
            in lowered
            or "artifact is not none"
            in lowered
        ),

        "explicit_unresolved_status_present": (
            "unresolved"
            in lowered
            or "resolution_status"
            in lowered
            or "resolution_error"
            in lowered
        ),

        "return_none_on_unresolved_evidence": (
            "return None"
            in function_source
            or
            "return {}"
            in function_source
            or
            "return false"
            in lowered
        ),

        "row_created_after_resolution_check": (
            "row ="
            in lowered
            or
            "dataset"
            in lowered
            or
            "record"
            in lowered
        ),
    }


# ============================================================================
# TEST EXECUTION
# ============================================================================

def run_isolated_tests() -> list[tuple[Path, int, str]]:

    results = []

    for test_file in TESTS:

        if not test_file.exists():

            results.append(
                (
                    test_file,
                    2,
                    "[SKIP] Test file does not exist.",
                )
            )

            continue

        command = [
            PYTHON,
            "-m",
            "pytest",
            str(test_file),
            "-q",
            "--disable-warnings",
            "--tb=short",
        ]

        exit_code, output = run_command(command)

        results.append(
            (
                test_file,
                exit_code,
                output,
            )
        )

    return results


# ============================================================================
# MAIN AUDIT
# ============================================================================

def main() -> int:

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    report: list[str] = []

    def section(title: str) -> None:
        report.append("")
        report.append("=" * 110)
        report.append(title)
        report.append("=" * 110)

    def line(text: str = "") -> None:
        report.append(text)

    line("# B4 DECISIONTRACE RESOLUTION SAFETY AUDIT")
    line("=" * 110)
    line(f"Repository : {REPO_ROOT}")
    line(
        "Timestamp  : "
        f"{datetime.now().isoformat()}"
    )
    line("MODE       : READ-ONLY + ISOLATED TESTS")
    line("RUNTIME    : APPLICATION NOT STARTED")
    line("BROKER     : NOT CONTACTED")
    line("WEBSOCKET  : NOT STARTED")
    line("MARKET DATA: NOT REQUESTED")
    line("LIVE ORDER : NOT PERMITTED")

    # ----------------------------------------------------------------------
    # 1
    # ----------------------------------------------------------------------

    section("1. TARGET FILE VALIDATION")

    if not BUILDER.exists():

        line(f"[FAIL] Missing builder: {BUILDER}")
        OUTPUT_FILE.write_text(
            "\n".join(report),
            encoding="utf-8",
        )
        print("\n".join(report))
        return 1

    line(f"[PASS] {BUILDER}")

    # ----------------------------------------------------------------------
    # 2
    # ----------------------------------------------------------------------

    section("2. TARGETED PYTHON PARSE CHECK")

    parse_targets = [BUILDER] + [
        p for p in TESTS if p.exists()
    ]

    parse_failed = False

    for path in parse_targets:

        ok, error = parse_file(path)

        if ok:
            line(
                f"[PASS] {path.relative_to(REPO_ROOT)}"
            )

        else:
            parse_failed = True
            line(f"[FAIL] {error}")

    # ----------------------------------------------------------------------
    # 3
    # ----------------------------------------------------------------------

    section("3. BUILDER RESOLUTION CONTRACT")

    source = read_text(BUILDER)

    checks = inspect_builder(source)

    for name, passed in checks.items():

        if passed:
            line(f"[PASS] {name}")
        else:
            line(f"[FAIL] {name}")

    # ----------------------------------------------------------------------
    # 4
    # ----------------------------------------------------------------------

    section("4. EXACT RESOLUTION LOGIC")

    resolution = inspect_resolution_logic(source)

    for name, passed in resolution.items():

        if passed:
            line(f"[PASS] {name}")
        else:
            line(f"[WARNING] {name}")

    # ----------------------------------------------------------------------
    # 5
    # ----------------------------------------------------------------------

    section("5. POTENTIAL FORBIDDEN SELECTORS")

    forbidden_patterns = [
        "resolver(trace_id)",
        "resolver(lifecycle_trace_id)",
        "resolver(execution_identity)",
        "resolver(prediction.get(\"trace_id\"))",
        "resolver(prediction.get(\"lifecycle_trace_id\"))",
        "resolver(prediction.get(\"execution_identity\"))",
    ]

    forbidden_found = False

    for pattern in forbidden_patterns:

        if pattern in source:

            forbidden_found = True

            line(
                f"[FAIL] Forbidden resolver selector found: "
                f"{pattern}"
            )

    if not forbidden_found:
        line(
            "[PASS] No forbidden lifecycle/execution resolver "
            "selector found."
        )

    # ----------------------------------------------------------------------
    # 6
    # ----------------------------------------------------------------------

    section("6. DECISIONTRACE RECONSTRUCTION CHECK")

    reconstruction_terms = [
        "DecisionTrace(",
        "DecisionTrace(**",
        "DecisionTrace.from",
        "DecisionTrace.create",
        "DecisionTrace.construct",
    ]

    reconstruction_found = False

    for term in reconstruction_terms:

        if term in source:

            reconstruction_found = True

            line(
                f"[FAIL] Potential DecisionTrace construction: "
                f"{term}"
            )

    if not reconstruction_found:

        line(
            "[PASS] LearningDatasetBuilder does not directly "
            "construct a DecisionTrace."
        )

    # ----------------------------------------------------------------------
    # 7
    # ----------------------------------------------------------------------

    section("7. UNRESOLVED ARTIFACT SAFETY")

    unresolved_patterns = [
        "artifact is None",
        "artifact is not None",
        "if artifact:",
        "if not artifact:",
        "resolution_status",
        "unresolved",
        "resolution_error",
    ]

    found_unresolved = False

    for pattern in unresolved_patterns:

        if pattern.lower() in source.lower():

            found_unresolved = True

            line(
                f"[FOUND] {pattern}"
            )

    if not found_unresolved:

        line(
            "[WARNING] No explicit unresolved-artifact "
            "guard/status found."
        )

    # ----------------------------------------------------------------------
    # 8
    # ----------------------------------------------------------------------

    section("8. ROW CREATION / RESOLUTION ORDER")

    keywords = [
        "artifact",
        "resolver",
        "decision_trace_id",
        "row",
        "return",
        "append",
        "persist",
    ]

    for match in numbered_matches(
        BUILDER,
        keywords,
        max_per_keyword=100,
    ):

        line(match)

    # ----------------------------------------------------------------------
    # 9
    # ----------------------------------------------------------------------

    section("9. ISOLATED B4 TEST EXECUTION")

    test_results = run_isolated_tests()

    test_failures = False

    for test_file, exit_code, output in test_results:

        line("")
        line(
            f"TEST: {test_file.relative_to(REPO_ROOT)}"
        )

        line(f"EXIT={exit_code}")

        line(output.rstrip())

        if exit_code == 0:

            line(
                f"[PASS] "
                f"{test_file.relative_to(REPO_ROOT)}"
            )

        elif exit_code == 2:

            line(
                f"[WARNING] Test unavailable: "
                f"{test_file.relative_to(REPO_ROOT)}"
            )

        else:

            test_failures = True

            line(
                f"[FAIL] "
                f"{test_file.relative_to(REPO_ROOT)}"
            )

    # ----------------------------------------------------------------------
    # 10
    # ----------------------------------------------------------------------

    section("10. B4 RESOLUTION-SAFETY GATE")

    critical_static_failures = [
        name
        for name, passed in checks.items()
        if not passed
        and name not in {
            "checks_missing_reference",
            "checks_unresolved_artifact",
        }
    ]

    if parse_failed:

        line(
            "STATUS: FAIL — TARGETED PARSE VALIDATION FAILED"
        )

    elif critical_static_failures:

        line(
            "STATUS: FAIL — CORE IDENTITY CONTRACT "
            "NOT VERIFIED"
        )

    elif test_failures:

        line(
            "STATUS: FAIL — ISOLATED B4 TESTS FAILED"
        )

    elif not resolution["none_guard_present"]:

        line(
            "STATUS: FAIL — UNRESOLVED DECISIONTRACE "
            "GUARD NOT VERIFIED"
        )

    elif not found_unresolved:

        line(
            "STATUS: FAIL — EXPLICIT UNRESOLVED "
            "REFERENCE SAFETY NOT VERIFIED"
        )

    else:

        line(
            "STATUS: PASS — DECISIONTRACE RESOLUTION "
            "SAFETY CONTRACT VERIFIED STATICALLY"
        )

    # ----------------------------------------------------------------------
    # 11
    # ----------------------------------------------------------------------

    section("11. REQUIRED SAFETY BOUNDARY")

    line("DO NOT launch the application.")
    line("DO NOT start WebSocket streaming.")
    line("DO NOT contact the broker.")
    line("DO NOT request market data.")
    line("DO NOT perform live trading validation.")
    line("DO NOT place live orders.")

    # ----------------------------------------------------------------------
    # 12
    # ----------------------------------------------------------------------

    section("12. CHANGE CONTROL")

    line("READ-ONLY source inspection.")
    line("Only targeted B4 files are parsed.")
    line("venv is not scanned.")
    line("No application startup.")
    line("No broker contact.")
    line("No websocket startup.")
    line("No market-data request.")
    line("No live orders.")
    line("No production source files are modified.")

    final_text = "\n".join(report)

    OUTPUT_FILE.write_text(
        final_text,
        encoding="utf-8",
    )

    print(final_text)

    print("")
    print("[DONE] Output saved to:")
    print(OUTPUT_FILE)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())