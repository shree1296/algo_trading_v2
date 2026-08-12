from __future__ import annotations

import subprocess
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parent
OUTPUT = ROOT / "b5_test_path_reconciliation_output.txt"

TARGET_NAME = "test_phase2c_b5_learning_consumption.py"


def run(cmd: str):
    result = subprocess.run(
        cmd,
        cwd=ROOT,
        shell=True,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
    )
    return result.returncode, result.stdout


def section(f, title, cmd, code, output):
    f.write("\n" + "=" * 110 + "\n")
    f.write(title + "\n")
    f.write("=" * 110 + "\n")
    f.write(f"$ {cmd}\n")
    f.write(f"EXIT={code}\n")
    f.write(output)
    if not output.endswith("\n"):
        f.write("\n")


def main():
    results = []

    print("=" * 80)
    print("B5 TEST PATH RECONCILIATION AUDIT")
    print("=" * 80)
    print(f"Repository: {ROOT}")
    print(f"Output:     {OUTPUT}")
    print("MODE: READ-ONLY")
    print("MARKET SAFETY: No runtime/broker/application startup")
    print()

    commands = [
        (
            "1. ALL FILESYSTEM MATCHES",
            f'Get-ChildItem -Recurse -File -Filter "{TARGET_NAME}" | Select-Object FullName',
        ),
        (
            "2. ALL GIT-TRACKED MATCHES",
            f'git ls-files | findstr /I "{TARGET_NAME}"',
        ),
        (
            "3. FILE HISTORY",
            f'git log --all --full-history --oneline -- "{TARGET_NAME}" "backend_v2/tests/{TARGET_NAME}"',
        ),
        (
            "4. PATH HISTORY",
            f'git log --all --name-status --full-history -- "{TARGET_NAME}" "backend_v2/tests/{TARGET_NAME}"',
        ),
        (
            "5. TEST REFERENCES",
            f'git grep -n -E "{TARGET_NAME}|phase2c_b5_learning_consumption" -- .',
        ),
        (
            "6. CURRENT STATUS",
            "git status --short",
        ),
        (
            "7. CURRENT DIFF STAT",
            "git diff --stat",
        ),
    ]

    for title, cmd in commands:
        print(f"Running: {title}")
        code, output = run(cmd)
        results.append((title, cmd, code, output))

    # Inspect exact HEAD paths.
    code, tracked = run("git ls-tree -r --name-only HEAD")

    head_matches = [
        line.strip()
        for line in tracked.splitlines()
        if TARGET_NAME in line
    ]

    print()
    print("HEAD matches:")
    for path in head_matches:
        print("  ", path)

    if "test_phase2c_b5_learning_consumption.py" in head_matches:
        print("[PASS] Test exists in HEAD at repository root.")
    elif "backend_v2/tests/test_phase2c_b5_learning_consumption.py" in head_matches:
        print("[PASS] Test exists in expected backend test path.")
    else:
        print("[FAIL] Test not found in HEAD.")

    with OUTPUT.open("w", encoding="utf-8") as f:
        f.write("B5 TEST PATH RECONCILIATION AUDIT\n")
        f.write(f"Repository: {ROOT}\n")
        f.write("MODE: READ-ONLY\n")
        f.write("MARKET SAFETY: ENABLED\n")

        for item in results:
            section(f, *item)

        f.write("\n" + "=" * 110 + "\n")
        f.write("HEAD MATCH ANALYSIS\n")
        f.write("=" * 110 + "\n")

        for path in head_matches:
            f.write(path + "\n")

    print()
    print(f"[DONE] Output: {OUTPUT}")


if __name__ == "__main__":
    sys.exit(main())