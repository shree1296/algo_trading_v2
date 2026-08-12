from __future__ import annotations

import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parent
TARGET = "test_phase2c_b5_learning_consumption.py"
OUTPUT = ROOT / "b5_pytest_discovery_audit_output.txt"


def run(command: list[str]) -> tuple[int, str]:
    result = subprocess.run(
        command,
        cwd=ROOT,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        shell=False,
    )
    return result.returncode, result.stdout


def write_section(
    fh,
    title: str,
    command: list[str],
    code: int,
    output: str,
):
    fh.write("\n")
    fh.write("=" * 110 + "\n")
    fh.write(title + "\n")
    fh.write("=" * 110 + "\n")
    fh.write("$ " + " ".join(command) + "\n")
    fh.write(f"EXIT={code}\n")
    fh.write(output)

    if not output.endswith("\n"):
        fh.write("\n")


def main():
    print("=" * 80)
    print("B5 PYTEST DISCOVERY + CANONICAL PATH AUDIT")
    print("=" * 80)
    print(f"Repository : {ROOT}")
    print(f"Target     : {TARGET}")
    print(f"Output     : {OUTPUT}")
    print("MODE       : READ-ONLY")
    print("MARKET     : NO RUNTIME / NO BROKER / NO APPLICATION START")
    print()

    sections = []

    # ------------------------------------------------------------------
    # 1. Python filesystem discovery
    # ------------------------------------------------------------------

    filesystem_matches = sorted(
        path
        for path in ROOT.rglob(TARGET)
        if path.is_file()
    )

    sections.append(
        (
            "1. PYTHON FILESYSTEM DISCOVERY",
            ["<python filesystem scan>"],
            0,
            "\n".join(str(p.relative_to(ROOT)) for p in filesystem_matches)
            + ("\n" if filesystem_matches else ""),
        )
    )

    # ------------------------------------------------------------------
    # 2. Git tracked path
    # ------------------------------------------------------------------

    code, output = run(
        ["git", "ls-files", "--", TARGET, f"**/{TARGET}"]
    )

    sections.append(
        (
            "2. GIT TRACKED TEST PATHS",
            ["git", "ls-files", "--", TARGET, f"**/{TARGET}"],
            code,
            output,
        )
    )

    # ------------------------------------------------------------------
    # 3. pytest configuration
    # ------------------------------------------------------------------

    pytest_config = ROOT / "pytest.ini"

    if pytest_config.exists():
        config_output = pytest_config.read_text(
            encoding="utf-8",
            errors="replace",
        )
        sections.append(
            (
                "3. PYTEST.INI",
                ["<read pytest.ini>"],
                0,
                config_output,
            )
        )
    else:
        sections.append(
            (
                "3. PYTEST.INI",
                ["<pytest.ini>"],
                1,
                "pytest.ini NOT FOUND\n",
            )
        )

    # ------------------------------------------------------------------
    # 4. pytest --collect-only for canonical root test
    #
    # IMPORTANT:
    # This does NOT execute tests.
    # ------------------------------------------------------------------

    code, output = run(
        [
            sys.executable,
            "-m",
            "pytest",
            TARGET,
            "--collect-only",
            "-q",
        ]
    )

    sections.append(
        (
            "4. PYTEST COLLECT-ONLY — CANONICAL ROOT TEST",
            [
                sys.executable,
                "-m",
                "pytest",
                TARGET,
                "--collect-only",
                "-q",
            ],
            code,
            output,
        )
    )

    # ------------------------------------------------------------------
    # 5. pytest --collect-only using backend_v2/tests expected path
    #
    # This is expected to fail if that path does not exist.
    # It is diagnostic only.
    # ------------------------------------------------------------------

    expected_path = ROOT / "backend_v2" / "tests" / TARGET

    code, output = run(
        [
            sys.executable,
            "-m",
            "pytest",
            str(expected_path),
            "--collect-only",
            "-q",
        ]
    )

    sections.append(
        (
            "5. PYTEST COLLECT-ONLY — OLD EXPECTED PATH",
            [
                sys.executable,
                "-m",
                "pytest",
                str(expected_path),
                "--collect-only",
                "-q",
            ],
            code,
            output,
        )
    )

    # ------------------------------------------------------------------
    # 6. Git history
    # ------------------------------------------------------------------

    code, output = run(
        [
            "git",
            "log",
            "--all",
            "--full-history",
            "--format=%H%n%h %ad %s",
            "--date=iso",
            "--",
            TARGET,
            f"backend_v2/tests/{TARGET}",
        ]
    )

    sections.append(
        (
            "6. FULL TEST PATH HISTORY",
            [
                "git",
                "log",
                "--all",
                "--full-history",
                "--format=%H%n%h %ad %s",
                "--date=iso",
                "--",
                TARGET,
                f"backend_v2/tests/{TARGET}",
            ],
            code,
            output,
        )
    )

    # ------------------------------------------------------------------
    # 7. pytest test discovery configuration
    # ------------------------------------------------------------------

    code, output = run(
        [
            sys.executable,
            "-m",
            "pytest",
            "--collect-only",
            "-q",
        ]
    )

    sections.append(
        (
            "7. FULL PYTEST COLLECTION",
            [
                sys.executable,
                "-m",
                "pytest",
                "--collect-only",
                "-q",
            ],
            code,
            output,
        )
    )

    # ------------------------------------------------------------------
    # 8. Repository status — evidence only
    # ------------------------------------------------------------------

    code, output = run(
        ["git", "status", "--short"]
    )

    sections.append(
        (
            "8. GIT STATUS",
            ["git", "status", "--short"],
            code,
            output,
        )
    )

    # ------------------------------------------------------------------
    # 9. Final forensic conclusion
    # ------------------------------------------------------------------

    if not filesystem_matches:
        conclusion = (
            "[FAIL] Canonical B5 test is not present on filesystem."
        )
    elif len(filesystem_matches) == 1:
        canonical = filesystem_matches[0].relative_to(ROOT)

        if str(canonical).replace("\\", "/") == TARGET:
            conclusion = (
                "[PASS] Exactly one B5 test exists and its canonical "
                "filesystem location is repository root."
            )
        else:
            conclusion = (
                "[WARN] B5 test exists, but filesystem location differs "
                "from repository-root expectation."
            )
    else:
        conclusion = (
            "[WARN] Multiple filesystem copies of the B5 test exist. "
            "Do not modify anything until duplication is reviewed."
        )

    sections.append(
        (
            "9. FORENSIC CONCLUSION",
            ["<analysis>"],
            0,
            conclusion + "\n",
        )
    )

    # ------------------------------------------------------------------
    # Write output
    # ------------------------------------------------------------------

    with OUTPUT.open("w", encoding="utf-8") as fh:
        fh.write("B5 PYTEST DISCOVERY + CANONICAL PATH AUDIT\n")
        fh.write("=" * 110 + "\n")
        fh.write(f"Repository: {ROOT}\n")
        fh.write(f"Target: {TARGET}\n")
        fh.write("MODE: READ-ONLY\n")
        fh.write("MARKET SAFETY: ENABLED\n")

        for title, command, code, output in sections:
            write_section(
                fh,
                title,
                command,
                code,
                output,
            )

    print()
    print("[DONE]")
    print(f"Output saved to:")
    print(OUTPUT)
    print()
    print(conclusion)


if __name__ == "__main__":
    main()