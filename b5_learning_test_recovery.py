from __future__ import annotations

import subprocess
from pathlib import Path
import sys


REPO = Path(__file__).resolve().parent

TARGET = REPO / "backend_v2" / "tests" / "test_phase2c_b5_learning_consumption.py"

OUTPUT = REPO / "b5_learning_test_recovery_output.txt"


def run(cmd: str) -> tuple[int, str]:
    print(f"\n$ {cmd}")

    result = subprocess.run(
        cmd,
        cwd=REPO,
        shell=True,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
    )

    print(result.stdout)

    return result.returncode, result.stdout


def write_section(handle, title, command, code, output):
    handle.write("\n")
    handle.write("=" * 110 + "\n")
    handle.write(title + "\n")
    handle.write("=" * 110 + "\n")
    handle.write(f"$ {command}\n")
    handle.write(f"EXIT={code}\n")
    handle.write(output)
    if not output.endswith("\n"):
        handle.write("\n")


def main():
    print("=" * 80)
    print("B5 LEARNING TEST RECOVERY + REGRESSION AUDIT")
    print("=" * 80)
    print(f"Repository : {REPO}")
    print(f"Target     : {TARGET}")
    print(f"Output     : {OUTPUT}")
    print()
    print("LIVE MARKET SAFETY: ENABLED")
    print("This script does NOT start the application, broker, EventBus, or trading runtime.")
    print()

    sections = []

    # ------------------------------------------------------------------
    # 1. Repository state
    # ------------------------------------------------------------------

    cmd = "git status --short"
    code, output = run(cmd)
    sections.append(("1. CURRENT GIT STATUS", cmd, code, output))

    # ------------------------------------------------------------------
    # 2. Verify exact path in HEAD
    # ------------------------------------------------------------------

    cmd = "git ls-tree -r --name-only HEAD"
    code, output = run(cmd)

    matching = [
        line.strip()
        for line in output.splitlines()
        if "test_phase2c_b5_learning_consumption.py" in line
    ]

    sections.append(
        (
            "2. B5 LEARNING TEST PATHS PRESENT IN HEAD",
            cmd,
            code,
            output,
        )
    )

    print("\nDetected matching HEAD paths:")
    for path in matching:
        print(f"  {path}")

    # ------------------------------------------------------------------
    # 3. Show exact HEAD file metadata
    # ------------------------------------------------------------------

    cmd = (
        "git log --all --full-history "
        "--format=\"%H%n%h %ad %s\" --date=iso "
        "-- backend_v2/tests/test_phase2c_b5_learning_consumption.py "
        "test_phase2c_b5_learning_consumption.py"
    )

    code, output = run(cmd)

    sections.append(
        (
            "3. B5 LEARNING TEST HISTORY",
            cmd,
            code,
            output,
        )
    )

    # ------------------------------------------------------------------
    # 4. Verify exact canonical HEAD content exists
    # ------------------------------------------------------------------

    head_path = None

    preferred = (
        "backend_v2/tests/test_phase2c_b5_learning_consumption.py"
    )

    if preferred in matching:
        head_path = preferred
    else:
        root_match = "test_phase2c_b5_learning_consumption.py"

        if root_match in matching:
            head_path = root_match

    if head_path is None:
        print("\n[FAIL] Canonical B5 learning test was NOT found in HEAD.")
        print("STOPPING. No files were modified.")

        with OUTPUT.open("w", encoding="utf-8") as f:
            f.write("B5 LEARNING TEST RECOVERY AUDIT\n")
            f.write("\n[FAIL] test_phase2c_b5_learning_consumption.py not found in HEAD.\n")
            f.write("\n")
            for title, command, c, out in sections:
                write_section(f, title, command, c, out)

        return 1

    print(f"\n[PASS] Canonical HEAD path: {head_path}")

    # ------------------------------------------------------------------
    # 5. Extract HEAD file content into memory for verification
    # ------------------------------------------------------------------

    cmd = f'git show HEAD:"{head_path}"'
    code, output = run(cmd)

    sections.append(
        (
            "4. COMPLETE CANONICAL TEST CONTENT FROM HEAD",
            cmd,
            code,
            output,
        )
    )

    if code != 0:
        print("\n[FAIL] Unable to read canonical test from HEAD.")
        print("STOPPING.")
        return 1

    # ------------------------------------------------------------------
    # 6. Restore ONLY the expected working-tree path
    # ------------------------------------------------------------------

    if TARGET.exists():
        print(f"\n[PRESENT] Working-tree test already exists:")
        print(f"          {TARGET}")

    else:
        if head_path != preferred:
            print(
                "\n[STOP] HEAD contains the test at a different path:"
                f"\n      {head_path}"
            )
            print(
                "\nNo automatic move/copy will be performed."
                "\nInspect the repository structure manually."
            )
            return 2

        cmd = (
            "git restore --source=HEAD -- "
            "backend_v2/tests/test_phase2c_b5_learning_consumption.py"
        )

        code, output = run(cmd)

        sections.append(
            (
                "5. RESTORE MISSING TEST FROM HEAD",
                cmd,
                code,
                output,
            )
        )

        if code != 0:
            print("\n[FAIL] Restoration failed.")
            return 1

        print("\n[PASS] Test restored from HEAD.")

    # ------------------------------------------------------------------
    # 7. Verify restored file is byte-equivalent to HEAD
    # ------------------------------------------------------------------

    cmd = (
        "git diff --no-ext-diff -- "
        "backend_v2/tests/test_phase2c_b5_learning_consumption.py"
    )

    code, output = run(cmd)

    sections.append(
        (
            "6. RESTORED TEST WORKTREE DIFF",
            cmd,
            code,
            output,
        )
    )

    if output.strip():
        print(
            "\n[WARNING] Restored file differs from HEAD."
            "\nThis should not happen for a clean git restore."
        )
    else:
        print("\n[PASS] Restored test matches HEAD exactly.")

    # ------------------------------------------------------------------
    # 8. py_compile only the recovered test
    # ------------------------------------------------------------------

    cmd = (
        "python -m py_compile "
        "backend_v2/tests/test_phase2c_b5_learning_consumption.py"
    )

    code, output = run(cmd)

    sections.append(
        (
            "7. PY_COMPILE RECOVERED TEST",
            cmd,
            code,
            output,
        )
    )

    if code != 0:
        print("\n[FAIL] Recovered test has a syntax/compile error.")
        return 1

    print("\n[PASS] Recovered test compiles.")

    # ------------------------------------------------------------------
    # 9. Run ONLY recovered test
    # ------------------------------------------------------------------

    cmd = (
        "python -m pytest "
        "backend_v2/tests/test_phase2c_b5_learning_consumption.py -q"
    )

    code, output = run(cmd)

    sections.append(
        (
            "8. RECOVERED B5 LEARNING TEST",
            cmd,
            code,
            output,
        )
    )

    if code != 0:
        print(
            "\n[FAIL] Recovered B5 learning-consumption test failed."
            "\nSTOPPING before broader regressions."
        )

        with OUTPUT.open("w", encoding="utf-8") as f:
            f.write("B5 LEARNING TEST RECOVERY AUDIT\n")
            f.write(f"Repository: {REPO}\n")
            f.write(f"Target: {TARGET}\n")
            f.write("\n")
            for title, command, c, out in sections:
                write_section(f, title, command, c, out)

        return 1

    print("\n[PASS] Recovered B5 learning-consumption test.")

    # ------------------------------------------------------------------
    # 10. B1/B5 focused regression
    # ------------------------------------------------------------------

    cmd = (
        "python -m pytest "
        "backend_v2/tests/test_phase2b_decision_trace.py "
        "backend_v2/tests/test_phase2c_b1_full_chain.py "
        "backend_v2/tests/test_phase2c_b5_entry_contract.py "
        "backend_v2/tests/test_phase2c_b5_learning_consumption.py "
        "backend_v2/tests/test_layer19_capital.py -q"
    )

    code, output = run(cmd)

    sections.append(
        (
            "9. B1/B5 FOCUSED REGRESSION",
            cmd,
            code,
            output,
        )
    )

    # ------------------------------------------------------------------
    # 11. B4/B6/B7 lineage regression
    # ------------------------------------------------------------------

    cmd = (
        "python -m pytest "
        "backend_v2/tests/test_phase2c_b4_learning_dataset_runtime.py "
        "backend_v2/tests/test_phase2c_b6_outcome_runtime_wiring.py "
        "backend_v2/tests/test_layer10_outcomes.py "
        "backend_v2/tests/test_layer8_execution.py -q"
    )

    code, output = run(cmd)

    sections.append(
        (
            "10. B4/B6/B7 LINEAGE REGRESSION",
            cmd,
            code,
            output,
        )
    )

    # ------------------------------------------------------------------
    # 12. Final status
    # ------------------------------------------------------------------

    cmd = "git status --short"
    code, output = run(cmd)

    sections.append(
        (
            "11. FINAL GIT STATUS",
            cmd,
            code,
            output,
        )
    )

    # ------------------------------------------------------------------
    # 13. Diff stat
    # ------------------------------------------------------------------

    cmd = "git diff --stat"
    code, output = run(cmd)

    sections.append(
        (
            "12. FINAL GIT DIFF STAT",
            cmd,
            code,
            output,
        )
    )

    # ------------------------------------------------------------------
    # Save complete audit
    # ------------------------------------------------------------------

    with OUTPUT.open("w", encoding="utf-8") as f:
        f.write("B5 LEARNING TEST RECOVERY + REGRESSION AUDIT\n")
        f.write(f"Repository: {REPO}\n")
        f.write(f"Target: {TARGET}\n")
        f.write("LIVE MARKET SAFETY: ENABLED\n")
        f.write("\n")

        for title, command, c, out in sections:
            write_section(f, title, command, c, out)

    print()
    print("=" * 80)
    print("AUDIT COMPLETE")
    print("=" * 80)
    print(f"Output saved to:")
    print(OUTPUT)
    print()

    print("IMPORTANT:")
    print("- No production source code was intentionally modified.")
    print("- No broker/runtime was started.")
    print("- No orders were placed.")
    print("- No EventBus events were intentionally published.")
    print("- No reset/rebase/commit/push was performed.")
    print()

    return 0


if __name__ == "__main__":
    sys.exit(main())