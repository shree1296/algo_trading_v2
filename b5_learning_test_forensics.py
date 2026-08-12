from __future__ import annotations

import subprocess
from pathlib import Path


ROOT = Path(__file__).resolve().parent
OUTPUT = ROOT / "b5_learning_test_forensics_output.txt"

TARGET = "test_phase2c_b5_learning_consumption.py"


def run_git(args: list[str]) -> tuple[int, str]:
    result = subprocess.run(
        ["git", *args],
        cwd=ROOT,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        encoding="utf-8",
        errors="replace",
    )
    return result.returncode, result.stdout


def run_cmd(args: list[str]) -> tuple[int, str]:
    result = subprocess.run(
        args,
        cwd=ROOT,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        encoding="utf-8",
        errors="replace",
    )
    return result.returncode, result.stdout


def section(title: str, output: list[str]) -> None:
    output.append("")
    output.append("=" * 110)
    output.append(title)
    output.append("=" * 110)


def main() -> int:

    output: list[str] = []

    output.append("B5 LEARNING TEST FORENSIC AUDIT")
    output.append("")
    output.append(f"Repository: {ROOT}")
    output.append(f"Target:     {TARGET}")
    output.append("")
    output.append("MODE: READ-ONLY")
    output.append("LIVE MARKET SAFETY: ENABLED")
    output.append("")

    # -------------------------------------------------------------------------
    # 1. Current branch / commit
    # -------------------------------------------------------------------------

    section("1. CURRENT REPOSITORY STATE", output)

    rc, text = run_git(["status", "--short"])
    output.append("$ git status --short")
    output.append(f"EXIT={rc}")
    output.append(text.rstrip())

    rc, text = run_git(["log", "-5", "--oneline"])
    output.append("")
    output.append("$ git log -5 --oneline")
    output.append(f"EXIT={rc}")
    output.append(text.rstrip())

    # -------------------------------------------------------------------------
    # 2. Check current filesystem
    # -------------------------------------------------------------------------

    section("2. CURRENT FILESYSTEM CHECK", output)

    candidates = [
        ROOT / "backend_v2" / "tests" / TARGET,
        ROOT / "backend_v2" / "tests" / "test_phase2c_b5_entry_contract.py",
        ROOT / "backend_v2" / "tests" / "test_phase2c_b4_learning_dataset_runtime.py",
    ]

    for path in candidates:

        if path.exists():
            output.append(f"[PRESENT] {path.relative_to(ROOT)}")
        else:
            output.append(f"[MISSING] {path.relative_to(ROOT)}")

    # -------------------------------------------------------------------------
    # 3. Git tree search
    # -------------------------------------------------------------------------

    section("3. GIT TREE SEARCH FOR TARGET TEST", output)

    rc, text = run_git(
        [
            "ls-tree",
            "-r",
            "--name-only",
            "HEAD",
        ]
    )

    output.append("$ git ls-tree -r --name-only HEAD")
    output.append(f"EXIT={rc}")

    matches = [
        line
        for line in text.splitlines()
        if "b5_learning" in line.lower()
        or "learning_consumption" in line.lower()
    ]

    if matches:

        output.append("[FOUND] Matching files in HEAD:")

        for item in matches:
            output.append(f"  {item}")

    else:

        output.append(
            "[NOT FOUND] No B5 learning-consumption test file in HEAD."
        )

    # -------------------------------------------------------------------------
    # 4. Search complete git history
    # -------------------------------------------------------------------------

    section("4. COMPLETE GIT HISTORY SEARCH", output)

    rc, text = run_git(
        [
            "log",
            "--all",
            "--name-status",
            "--date=short",
            "--pretty=format:%h %ad %s",
            "--",
            "*b5*learning*",
            "*learning*consumption*",
        ]
    )

    output.append(
        "$ git log --all --name-status --date=short "
        "--pretty=format:%h %ad %s -- '*b5*learning*' '*learning*consumption*'"
    )
    output.append(f"EXIT={rc}")
    output.append(text.rstrip())

    # -------------------------------------------------------------------------
    # 5. Exact filename search through all commits
    # -------------------------------------------------------------------------

    section("5. EXACT FILENAME HISTORY", output)

    rc, text = run_git(
        [
            "log",
            "--all",
            "--full-history",
            "--name-status",
            "--",
            f"*{TARGET}",
        ]
    )

    output.append(
        f"$ git log --all --full-history --name-status -- '*{TARGET}'"
    )
    output.append(f"EXIT={rc}")

    if text.strip():
        output.append(text.rstrip())
    else:
        output.append(
            "[NO HISTORY] Exact target filename was not found in git history."
        )

    # -------------------------------------------------------------------------
    # 6. Search all commits for references to the filename
    # -------------------------------------------------------------------------

    section("6. COMMIT MESSAGE / PATCH REFERENCE SEARCH", output)

    rc, text = run_git(
        [
            "log",
            "--all",
            "--oneline",
            "--grep=b5",
            "--grep=learning",
            "--grep=consumption",
            "-i",
        ]
    )

    output.append(
        "$ git log --all --oneline --grep=b5 --grep=learning "
        "--grep=consumption -i"
    )
    output.append(f"EXIT={rc}")
    output.append(text.rstrip())

    # -------------------------------------------------------------------------
    # 7. Search repository text for the filename
    # -------------------------------------------------------------------------

    section("7. REPOSITORY REFERENCES TO MISSING TEST", output)

    rc, text = run_git(
        [
            "grep",
            "-n",
            "-E",
            TARGET,
            "--",
            ".",
        ]
    )

    output.append(
        f"$ git grep -n -E '{TARGET}' -- ."
    )
    output.append(f"EXIT={rc}")

    if text.strip():
        output.append(text.rstrip())
    else:
        output.append(
            "[NO REFERENCES] Filename not referenced by tracked repository text."
        )

    # -------------------------------------------------------------------------
    # 8. Search for test names from the historical B5 learning suite
    # -------------------------------------------------------------------------

    section("8. SEARCH FOR LEARNING-CONSUMPTION TEST FUNCTIONS", output)

    test_terms = [
        "learning_consumption",
        "decision_reference",
        "INCOMPLETE",
        "get_decision_trace",
        "decision_trace_id",
        "two_artifacts",
        "lifecycle_trace",
        "learning dataset",
    ]

    for term in test_terms:

        rc, text = run_git(
            [
                "grep",
                "-n",
                "-i",
                "-E",
                term,
                "--",
                "backend_v2/tests",
            ]
        )

        output.append("")
        output.append(
            f"--- SEARCH: {term} ---"
        )
        output.append(f"EXIT={rc}")

        if text.strip():
            output.append(text.rstrip())
        else:
            output.append("No matches.")

    # -------------------------------------------------------------------------
    # 9. Compare B4/B5 learning tests
    # -------------------------------------------------------------------------

    section("9. EXISTING LEARNING TEST FILES", output)

    rc, text = run_git(
        [
            "ls-files",
            "backend_v2/tests",
        ]
    )

    learning_tests = [
        line
        for line in text.splitlines()
        if "learning" in line.lower()
        or "phase2c_b" in line.lower()
    ]

    for item in learning_tests:
        output.append(item)

    # -------------------------------------------------------------------------
    # 10. Inspect historical commit that added B5 additions
    # -------------------------------------------------------------------------

    section("10. HISTORICAL B5 COMMIT INSPECTION", output)

    rc, text = run_git(
        [
            "show",
            "--name-status",
            "--format=fuller",
            "920e2eb",
        ]
    )

    output.append("$ git show --name-status --format=fuller 920e2eb")
    output.append(f"EXIT={rc}")
    output.append(text.rstrip())

    # -------------------------------------------------------------------------
    # 11. Inspect current B5 test imports / references
    # -------------------------------------------------------------------------

    section("11. CURRENT B5 TEST IMPORT / REFERENCE AUDIT", output)

    current_tests = [
        ROOT
        / "backend_v2"
        / "tests"
        / "test_phase2c_b5_entry_contract.py",

        ROOT
        / "backend_v2"
        / "tests"
        / "test_phase2c_b4_learning_dataset_runtime.py",
    ]

    for path in current_tests:

        if not path.exists():
            continue

        output.append("")
        output.append(f"--- {path.relative_to(ROOT)} ---")

        source = path.read_text(
            encoding="utf-8",
            errors="replace",
        )

        lines = source.splitlines()

        interesting = [
            (index + 1, line)
            for index, line in enumerate(lines)
            if any(
                term.lower() in line.lower()
                for term in [
                    "decision_trace_id",
                    "decision_reference",
                    "get_decision_trace",
                    "learning",
                    "INCOMPLETE",
                    "trace_id",
                    "lifecycle_trace_id",
                ]
            )
        ]

        for number, line in interesting:
            output.append(
                f"{number}: {line}"
            )

    # -------------------------------------------------------------------------
    # 12. Final forensic conclusion
    # -------------------------------------------------------------------------

    section("12. FORENSIC CONCLUSION", output)

    target_current = (
        ROOT
        / "backend_v2"
        / "tests"
        / TARGET
    ).exists()

    rc, tree_text = run_git(
        [
            "ls-tree",
            "-r",
            "--name-only",
            "HEAD",
        ]
    )

    target_in_head = any(
        line.endswith(TARGET)
        for line in tree_text.splitlines()
    )

    rc, history_text = run_git(
        [
            "log",
            "--all",
            "--full-history",
            "--name-only",
            "--",
            f"*{TARGET}",
        ]
    )

    target_in_history = TARGET in history_text

    if target_current:

        output.append(
            "[CONCLUSION] The B5 learning-consumption test exists locally."
        )

    elif target_in_head:

        output.append(
            "[CONCLUSION] The B5 learning-consumption test exists in HEAD "
            "but is missing from the working filesystem."
        )

    elif target_in_history:

        output.append(
            "[CONCLUSION] The B5 learning-consumption test existed historically "
            "but is absent from current HEAD."
        )

    else:

        output.append(
            "[CONCLUSION] The exact B5 learning-consumption test is absent "
            "from both current HEAD and searchable git history."
        )

    output.append("")
    output.append(
        "IMPORTANT: No source files were modified."
    )
    output.append(
        "IMPORTANT: No runtime trading components were instantiated."
    )
    output.append(
        "IMPORTANT: No EventBus events were published."
    )
    output.append(
        "IMPORTANT: No broker/order operations were performed."
    )
    output.append(
        "IMPORTANT: predictions.json was not touched."
    )

    # -------------------------------------------------------------------------
    # Save report
    # -------------------------------------------------------------------------

    OUTPUT.write_text(
        "\n".join(output),
        encoding="utf-8",
    )

    print("\n".join(output))

    print()
    print("=" * 110)
    print(f"REPORT CREATED: {OUTPUT}")
    print("=" * 110)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())