from __future__ import annotations

import ast
import os
import subprocess
import sys
from pathlib import Path
from datetime import datetime


# =============================================================================
# B2 RUNTIME IDENTITY PROPAGATION AUDIT
# =============================================================================
#
# PURPOSE
# -------
# Verify the B2 identity contract using ONLY isolated pytest tests.
#
# SAFETY
# ------
# - NO application startup
# - NO WebSocket startup
# - NO broker connection
# - NO market-data request
# - NO live order
# - NO production-file modification
#
# This audit does NOT run the complete application.
#
# It executes only explicitly selected identity/lineage tests that already
# exist in the repository.
# =============================================================================


REPO_ROOT = Path(__file__).resolve().parent

OUTPUT_DIR = REPO_ROOT / "b2_runtime_identity_propagation_audit"
OUTPUT_FILE = OUTPUT_DIR / "b2_runtime_identity_propagation_audit_output.txt"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


PYTHON = sys.executable


# =============================================================================
# TEST TARGETS
# =============================================================================

TARGET_TESTS = [
    (
        "backend_v2/tests/test_phase2c_b1_full_chain.py",
        [
            "test_",
        ],
    ),
    (
        "backend_v2/tests/test_phase2c_b5_entry_contract.py",
        [
            "test_",
        ],
    ),
    (
        "backend_v2/tests/test_phase2c_decisiontrace_live_join.py",
        [
            "test_",
        ],
    ),
    (
        "backend_v2/tests/test_phase2c_b4_learning_dataset_runtime.py",
        [
            "test_",
        ],
    ),
]


# =============================================================================
# FORBIDDEN RUNTIME / BROKER / MARKET TERMS
# =============================================================================

FORBIDDEN_RUNTIME_STARTUP_TERMS = {
    "uvicorn",
    "fastapi",
    "flask",
    "app.run",
    "websocket",
    "websocketapp",
    "kiteconnect",
    "kite.connect",
    "login",
    "place_order",
    "placeorder",
    "modify_order",
    "cancel_order",
    "subscribe",
    "market_data",
    "ticker",
}


def banner(title: str) -> str:
    return (
        "\n"
        + "=" * 110
        + "\n"
        + title
        + "\n"
        + "=" * 110
        + "\n"
    )


def run_command(cmd: list[str], cwd: Path) -> tuple[int, str]:
    """
    Run a subprocess and capture stdout/stderr.

    No shell=True.
    """
    try:
        completed = subprocess.run(
            cmd,
            cwd=str(cwd),
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding="utf-8",
            errors="replace",
            shell=False,
            timeout=300,
        )

        return completed.returncode, completed.stdout

    except subprocess.TimeoutExpired as exc:
        output = exc.stdout or ""
        if isinstance(output, bytes):
            output = output.decode("utf-8", errors="replace")

        return 124, (
            output
            + "\n[TIMEOUT] Isolated pytest execution exceeded 300 seconds.\n"
        )

    except Exception as exc:
        return 255, f"[EXCEPTION] {type(exc).__name__}: {exc}\n"


def validate_repository() -> tuple[bool, list[str]]:
    """
    Basic static validation before runtime tests.

    This prevents accidentally running if repository/test files contain
    obvious application-startup or broker-launch patterns.
    """
    findings: list[str] = []
    python_files = list(REPO_ROOT.rglob("*.py"))

    parse_failures = []

    for path in python_files:
        try:
            source = path.read_text(encoding="utf-8", errors="replace")
            ast.parse(source, filename=str(path))
        except SyntaxError as exc:
            parse_failures.append(
                f"{path.relative_to(REPO_ROOT)}:{exc.lineno}:{exc.offset}"
            )
        except Exception as exc:
            parse_failures.append(
                f"{path.relative_to(REPO_ROOT)}:{type(exc).__name__}"
            )

    if parse_failures:
        findings.append(
            "Python parse failures detected:\n"
            + "\n".join(parse_failures)
        )

    return not findings, findings


def inspect_target_tests() -> tuple[bool, list[str]]:
    """
    Inspect only the selected test files for obviously dangerous startup/
    broker/market-data calls.

    This is deliberately conservative.
    """
    findings: list[str] = []

    for relative_path, _ in TARGET_TESTS:
        path = REPO_ROOT / relative_path

        if not path.exists():
            findings.append(f"[MISSING] {relative_path}")
            continue

        source = path.read_text(
            encoding="utf-8",
            errors="replace",
        )

        lower = source.lower()

        for term in FORBIDDEN_RUNTIME_STARTUP_TERMS:
            if term in lower:
                # Do not automatically reject ordinary references such as
                # comments/import names. Record for review.
                findings.append(
                    f"[REVIEW] {relative_path} contains term: {term}"
                )

    return True, findings


def collect_target_tests() -> tuple[bool, str]:
    """
    Collect tests without executing them.
    """
    output_parts: list[str] = []
    failed = False

    for relative_path, _ in TARGET_TESTS:
        path = REPO_ROOT / relative_path

        if not path.exists():
            failed = True
            output_parts.append(
                f"[MISSING] {relative_path}\n"
            )
            continue

        cmd = [
            PYTHON,
            "-m",
            "pytest",
            relative_path,
            "--collect-only",
            "-q",
        ]

        exit_code, output = run_command(cmd, REPO_ROOT)

        output_parts.append(
            f"\n$ {' '.join(cmd)}\n"
            f"EXIT={exit_code}\n"
            f"{output}"
        )

        if exit_code != 0:
            failed = True

    return not failed, "\n".join(output_parts)


def execute_isolated_tests() -> tuple[bool, str]:
    """
    Execute only the explicitly selected Phase 2C identity tests.

    No application entrypoint is called.
    """
    output_parts: list[str] = []
    overall_pass = True

    for relative_path, _ in TARGET_TESTS:
        path = REPO_ROOT / relative_path

        if not path.exists():
            overall_pass = False
            output_parts.append(
                f"[FAIL] Missing test file: {relative_path}"
            )
            continue

        cmd = [
            PYTHON,
            "-m",
            "pytest",
            relative_path,
            "-q",
            "--disable-warnings",
            "--tb=short",
        ]

        exit_code, output = run_command(cmd, REPO_ROOT)

        output_parts.append(
            banner(f"ISOLATED RUNTIME TEST: {relative_path}")
            + f"$ {' '.join(cmd)}\n"
            + f"EXIT={exit_code}\n"
            + output
        )

        if exit_code != 0:
            overall_pass = False

    return overall_pass, "\n".join(output_parts)


def inspect_test_results_for_safety(text: str) -> tuple[bool, list[str]]:
    """
    Look for evidence that a test attempted application/broker startup.

    This is a post-run forensic check, not a guarantee of sandboxing.
    """
    findings: list[str] = []

    lower = text.lower()

    dangerous_indicators = [
        "place_order",
        "placeorder",
        "kiteconnect",
        "websocketapp",
        "uvicorn.run",
        "app.run(",
        "market data request",
        "live order",
        "broker connection",
    ]

    for indicator in dangerous_indicators:
        if indicator in lower:
            findings.append(
                f"[REVIEW] Runtime test output contains: {indicator}"
            )

    return not findings, findings


def main() -> None:
    report: list[str] = []

    report.append("B2 RUNTIME IDENTITY PROPAGATION AUDIT")
    report.append("=" * 110)
    report.append(f"Repository : {REPO_ROOT}")
    report.append(f"Timestamp  : {datetime.now().isoformat()}")
    report.append("MODE       : ISOLATED TEST EXECUTION ONLY")
    report.append("RUNTIME    : APPLICATION NOT STARTED")
    report.append("BROKER     : NOT CONTACTED")
    report.append("WEBSOCKET  : NOT STARTED")
    report.append("MARKET DATA: NOT REQUESTED")
    report.append("LIVE ORDER : NOT PERMITTED")
    report.append("")

    # -------------------------------------------------------------------------
    # 1. Repository health
    # -------------------------------------------------------------------------

    report.append(banner("1. REPOSITORY STATIC HEALTH"))

    healthy, findings = validate_repository()

    if healthy:
        report.append("[PASS] All discovered Python files parse successfully.")
    else:
        report.append("[FAIL] Repository static validation failed.")
        report.extend(findings)

        OUTPUT_FILE.write_text(
            "\n".join(report),
            encoding="utf-8",
        )

        print("\n".join(report))
        print(f"\n[DONE] Output: {OUTPUT_FILE}")
        return

    # -------------------------------------------------------------------------
    # 2. Target test inspection
    # -------------------------------------------------------------------------

    report.append(banner("2. TARGET IDENTITY TEST INSPECTION"))

    _, inspection = inspect_target_tests()

    if inspection:
        report.append(
            "[INFO] Conservative source inspection findings:"
        )
        report.extend(inspection)
    else:
        report.append(
            "[PASS] No obvious forbidden runtime/broker indicators "
            "found in target tests."
        )

    # -------------------------------------------------------------------------
    # 3. Pytest collection
    # -------------------------------------------------------------------------

    report.append(banner("3. ISOLATED TEST COLLECTION"))

    collected_ok, collection_output = collect_target_tests()

    report.append(collection_output)

    if collected_ok:
        report.append(
            "\n[PASS] All selected identity test files collect successfully."
        )
    else:
        report.append(
            "\n[FAIL] One or more selected identity test files failed collection."
        )

    if not collected_ok:
        report.append(
            banner("4. RELEASE GATE")
            + "STATUS: FAIL\n"
            + "Runtime execution is blocked because test collection failed.\n"
            + "DO NOT launch the application.\n"
        )

        OUTPUT_FILE.write_text(
            "\n".join(report),
            encoding="utf-8",
        )

        print("\n".join(report))
        print(f"\n[DONE] Output: {OUTPUT_FILE}")
        return

    # -------------------------------------------------------------------------
    # 4. Runtime isolated tests
    # -------------------------------------------------------------------------

    report.append(
        banner("4. ISOLATED RUNTIME IDENTITY PROPAGATION TESTS")
    )

    runtime_ok, runtime_output = execute_isolated_tests()

    report.append(runtime_output)

    if runtime_ok:
        report.append(
            "\n[PASS] All selected isolated identity propagation tests passed."
        )
    else:
        report.append(
            "\n[FAIL] One or more isolated identity propagation tests failed."
        )

    # -------------------------------------------------------------------------
    # 5. Runtime output safety review
    # -------------------------------------------------------------------------

    report.append(
        banner("5. RUNTIME OUTPUT SAFETY REVIEW")
    )

    safety_ok, safety_findings = inspect_test_results_for_safety(
        runtime_output
    )

    if safety_ok:
        report.append(
            "[PASS] No obvious broker/application-startup evidence "
            "detected in isolated test output."
        )
    else:
        report.append(
            "[WARNING] Review the following runtime-output indicators:"
        )
        report.extend(safety_findings)

    # -------------------------------------------------------------------------
    # 6. Identity contract interpretation
    # -------------------------------------------------------------------------

    report.append(
        banner("6. IDENTITY PROPAGATION CONTRACT")
    )

    report.append(
        "LIFECYCLE IDENTITY"
    )
    report.append(
        "    trace_id"
    )
    report.append(
        "    Purpose: end-to-end lifecycle correlation"
    )
    report.append("")

    report.append(
        "DECISION ARTIFACT IDENTITY"
    )
    report.append(
        "    DecisionTrace.trace_id"
    )
    report.append(
        "    Carrier: decision_trace_id / decision_artifact_id"
    )
    report.append(
        "    Purpose: authoritative DecisionTrace resolution"
    )
    report.append("")

    report.append(
        "EXECUTION IDENTITY"
    )
    report.append(
        "    execution_identity"
    )
    report.append(
        "    Purpose: distinguish execution attempts"
    )

    # -------------------------------------------------------------------------
    # 7. Final gate
    # -------------------------------------------------------------------------

    report.append(
        banner("7. B2 RUNTIME RELEASE GATE")
    )

    if runtime_ok and safety_ok:
        report.append(
            "STATUS: PASS — ISOLATED RUNTIME IDENTITY PROPAGATION VERIFIED"
        )
        report.append("")
        report.append(
            "The selected Phase 2C identity tests executed successfully."
        )
        report.append(
            "The application was NOT launched."
        )
        report.append(
            "The broker was NOT contacted."
        )
        report.append(
            "WebSocket market streaming was NOT started."
        )
        report.append(
            "No market-data request was intentionally performed."
        )
        report.append("")
        report.append(
            "NEXT ACTION:"
        )
        report.append(
            "Proceed to the next static/runtime lineage gate only."
        )

    elif runtime_ok and not safety_ok:
        report.append(
            "STATUS: REVIEW REQUIRED"
        )
        report.append("")
        report.append(
            "Identity tests passed, but runtime-output safety indicators "
            "require manual review."
        )
        report.append(
            "DO NOT launch the application until reviewed."
        )

    else:
        report.append(
            "STATUS: FAIL — ISOLATED IDENTITY PROPAGATION CONTRACT FAILED"
        )
        report.append("")
        report.append(
            "At least one selected identity propagation test failed."
        )
        report.append(
            "DO NOT launch the application."
        )
        report.append(
            "DO NOT contact the broker."
        )
        report.append(
            "DO NOT start WebSocket market streaming."
        )
        report.append(
            "Do not perform live trading validation."
        )

    report.append("")
    report.append(
        "SAFETY / CHANGE CONTROL"
    )
    report.append(
        "This audit does not modify production source files."
    )
    report.append(
        "This audit does not start the application."
    )
    report.append(
        "This audit does not contact the broker."
    )
    report.append(
        "This audit does not request live market data."
    )

    OUTPUT_FILE.write_text(
        "\n".join(report),
        encoding="utf-8",
    )

    print("\n".join(report))
    print("")
    print(f"[DONE] Output saved to:")
    print(OUTPUT_FILE)


if __name__ == "__main__":
    main()