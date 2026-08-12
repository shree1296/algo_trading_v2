
from __future__ import annotations

import subprocess
from pathlib import Path
from datetime import datetime


REPO = Path.cwd()
OUTPUT = REPO / "B1_MANUAL_AUDIT_OUTPUT.txt"


def run_command(title: str, command: list[str]) -> str:
    lines = []
    lines.append("")
    lines.append("=" * 100)
    lines.append(title)
    lines.append("=" * 100)
    lines.append("")
    lines.append("COMMAND:")
    lines.append(" ".join(command))
    lines.append("")
    lines.append("OUTPUT:")
    lines.append("-" * 100)

    try:
        result = subprocess.run(
            command,
            cwd=REPO,
            text=True,
            capture_output=True,
            encoding="utf-8",
            errors="replace",
        )

        if result.stdout:
            lines.append(result.stdout.rstrip())

        if result.stderr:
            lines.append("")
            lines.append("[STDERR]")
            lines.append(result.stderr.rstrip())

        lines.append("")
        lines.append(f"[EXIT CODE] {result.returncode}")

    except Exception as exc:
        lines.append("")
        lines.append(f"[COMMAND ERROR] {type(exc).__name__}: {exc}")

    return "\n".join(lines)


def main() -> None:
    start = datetime.now().astimezone()

    output_parts = [
        "PHASE 2C — B1 MANUAL FORENSIC AUDIT",
        "=" * 100,
        "",
        f"Repository: {REPO}",
        f"Audit started: {start.isoformat()}",
        "",
        "Purpose:",
        "Read-only forensic audit for DecisionTrace ↔ live trace correlation.",
        "",
        "IMPORTANT:",
        "- No source files are modified by this script.",
        "- No git commit/push/reset/rebase operations are performed.",
        "- This script only executes read-only inspection commands.",
        "",
    ]

    # ------------------------------------------------------------------
    # 1. Repository state
    # ------------------------------------------------------------------
    output_parts.append(
        run_command(
            "STEP 1 — REPOSITORY STATE",
            ["git", "status"],
        )
    )

    output_parts.append(
        run_command(
            "STEP 1B — RECENT COMMITS",
            ["git", "log", "-5", "--oneline"],
        )
    )

    output_parts.append(
        run_command(
            "STEP 1C — BRANCH / REMOTE TRACKING",
            ["git", "branch", "-vv"],
        )
    )

    # ------------------------------------------------------------------
    # 2. All B1 identity references
    # ------------------------------------------------------------------
    output_parts.append(
        run_command(
            "STEP 2 — ALL B1 IDENTITY REFERENCES",
            [
                "git",
                "grep",
                "-n",
                "-E",
                "decision_artifact_id|decision_trace_id|lifecycle_trace_id|execution_identity|trace_id",
            ],
        )
    )

    # ------------------------------------------------------------------
    # 3. DecisionTrace definitions/usages
    # ------------------------------------------------------------------
    output_parts.append(
        run_command(
            "STEP 3 — DECISIONTRACE DEFINITIONS AND USAGES",
            [
                "git",
                "grep",
                "-n",
                "-E",
                "class DecisionTrace|DecisionTrace\\(",
            ],
        )
    )

    # ------------------------------------------------------------------
    # 4. Allocation identity
    # ------------------------------------------------------------------
    output_parts.append(
        run_command(
            "STEP 4 — ALLOCATION IDENTITY / CORRELATION",
            [
                "git",
                "grep",
                "-n",
                "-E",
                "allocation_id|allocation_identity|decision_artifact_id|decision_trace_id",
                "--",
                "backend_v2/layer8_risk",
                "backend_v2/layer19_capital",
            ],
        )
    )

    # ------------------------------------------------------------------
    # 5. Execution identity
    # ------------------------------------------------------------------
    output_parts.append(
        run_command(
            "STEP 5 — EXECUTION IDENTITY / CORRELATION",
            [
                "git",
                "grep",
                "-n",
                "-E",
                "execution_identity|execution_id|decision_artifact_id|decision_trace_id|trace_id",
                "--",
                "backend_v2/layer9_execution",
            ],
        )
    )

    # ------------------------------------------------------------------
    # 6. Outcome lineage
    # ------------------------------------------------------------------
    output_parts.append(
        run_command(
            "STEP 6 — OUTCOME / PREDICTION LINEAGE",
            [
                "git",
                "grep",
                "-n",
                "-E",
                "prediction_id|execution_identity|decision_artifact_id|decision_trace_id|trace_id",
                "--",
                "backend_v2/layer10_outcomes",
            ],
        )
    )

    # ------------------------------------------------------------------
    # 7A. Relevant B1/B2/B3/B6/B7 test files
    # ------------------------------------------------------------------
    output_parts.append(
        run_command(
            "STEP 7A — RELEVANT TEST FILES",
            [
                "powershell",
                "-NoProfile",
                "-Command",
                (
                    "Get-ChildItem backend_v2\\tests -Recurse -File | "
                    "Where-Object { $_.Name -match "
                    "'b1|decisiontrace|trace|lineage|execution|outcome' } | "
                    "Select-Object FullName"
                ),
            ],
        )
    )

    # ------------------------------------------------------------------
    # 7B. Test identity references
    # ------------------------------------------------------------------
    output_parts.append(
        run_command(
            "STEP 7B — IDENTITY REFERENCES INSIDE TESTS",
            [
                "git",
                "grep",
                "-n",
                "-E",
                "decision_artifact_id|decision_trace_id|lifecycle_trace_id|execution_identity|DecisionTrace",
                "--",
                "backend_v2/tests",
            ],
        )
    )

    # ------------------------------------------------------------------
    # Additional useful B1 context
    # ------------------------------------------------------------------
    output_parts.append(
        run_command(
            "ADDITIONAL — SIGNAL GENERATED EVENT REFERENCES",
            [
                "git",
                "grep",
                "-n",
                "-E",
                "SIGNAL_GENERATED_EVENT|PROBABILITY_UPDATED_EVENT",
                "--",
                "backend_v2",
            ],
        )
    )

    output_parts.append(
        run_command(
            "ADDITIONAL — ALLOCATION EVENT REFERENCES",
            [
                "git",
                "grep",
                "-n",
                "-E",
                "ALLOCAT|CAPITAL.*EVENT|EVENT.*CAPITAL",
                "--",
                "backend_v2",
            ],
        )
    )

    output_parts.append(
        run_command(
            "ADDITIONAL — EXECUTION EVENT REFERENCES",
            [
                "git",
                "grep",
                "-n",
                "-E",
                "EXECUTION.*EVENT|ORDER.*EVENT|EXECUT",
                "--",
                "backend_v2/layer9_execution",
            ],
        )
    )

    output_parts.append(
        run_command(
            "ADDITIONAL — OUTCOME EVENT REFERENCES",
            [
                "git",
                "grep",
                "-n",
                "-E",
                "OUTCOME.*EVENT|PREDICTION.*EVENT|OUTCOME",
                "--",
                "backend_v2/layer10_outcomes",
            ],
        )
    )

    end = datetime.now().astimezone()

    output_parts.extend(
        [
            "",
            "=" * 100,
            "AUDIT COMPLETE",
            "=" * 100,
            "",
            f"Audit finished: {end.isoformat()}",
            "",
            "No source modifications were performed by this script.",
            "No commit/push/reset/rebase operations were performed.",
            "",
        ]
    )

    OUTPUT.write_text(
        "\n".join(output_parts),
        encoding="utf-8",
    )

    print()
    print("=" * 80)
    print("B1 MANUAL AUDIT COMPLETE")
    print("=" * 80)
    print()
    print(f"Repository : {REPO}")
    print(f"Output     : {OUTPUT}")
    print()
    print("The audit output is ready to share.")
    print()


if __name__ == "__main__":
    main()
