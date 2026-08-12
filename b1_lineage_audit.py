from pathlib import Path
import subprocess


# ============================================================
# B1 LINEAGE AUDIT
# Runs 3 git grep commands and saves ALL results to ONE TXT.
# ============================================================

REPO_ROOT = Path(__file__).resolve().parent
OUTPUT_FILE = REPO_ROOT / "b1_lineage_audit_output.txt"


COMMANDS = [
    # --------------------------------------------------------
    # COMMAND 1
    # DecisionTrace / artifact identity across B1 layers
    # --------------------------------------------------------
    [
        "git",
        "grep",
        "-n",
        "-C",
        "8",
        "-E",
        "decision_trace_id|decision_artifact_id",
        "--",
        "backend_v2/layer7_signals",
        "backend_v2/layer8_risk",
        "backend_v2/layer9_execution",
        "backend_v2/layer10_outcomes",
        "backend_v2/layer19_capital",
    ],

    # --------------------------------------------------------
    # COMMAND 2
    # Live event flow across B1 layers
    # --------------------------------------------------------
    [
        "git",
        "grep",
        "-n",
        "-C",
        "8",
        "-E",
        "SIGNAL_GENERATED_EVENT|POSITION_OPENED_EVENT|EXECUTION",
        "--",
        "backend_v2/layer7_signals",
        "backend_v2/layer8_risk",
        "backend_v2/layer9_execution",
        "backend_v2/layer10_outcomes",
    ],

    # --------------------------------------------------------
    # COMMAND 3
    # B1-related tests
    # --------------------------------------------------------
    [
        "git",
        "grep",
        "-n",
        "-C",
        "8",
        "-E",
        "decision_trace_id",
        "--",
        "backend_v2/tests",
    ],
]


def run_command(command):
    """Run a command and capture stdout + stderr."""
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


def main():
    print("=" * 80)
    print("B1 LINEAGE AUDIT")
    print("=" * 80)
    print(f"Repository: {REPO_ROOT}")
    print(f"Output:     {OUTPUT_FILE}")
    print()

    sections = []

    # Header
    sections.append(
        "B1 DECISIONTRACE / LIVE TRACE LINEAGE AUDIT\n"
        f"Repository: {REPO_ROOT}\n"
        "=" * 100
    )

    # Execute all 3 commands
    for number, command in enumerate(COMMANDS, start=1):

        command_text = " ".join(command)

        print(f"Running command {number} of {len(COMMANDS)}...")
        print(command_text)

        return_code, output = run_command(command)

        sections.append(
            "\n"
            + "=" * 100
            + "\n"
            + f"COMMAND {number}\n"
            + "=" * 100
            + "\n"
            + command_text
            + "\n\n"
            + f"EXIT CODE: {return_code}\n"
            + "-" * 100
            + "\n"
            + (output if output else "[NO OUTPUT]")
        )

        print(f"Exit code: {return_code}")
        print()

    # Write everything into ONE TXT file
    OUTPUT_FILE.write_text(
        "\n".join(sections),
        encoding="utf-8",
    )

    print("=" * 80)
    print("B1 AUDIT COMPLETE")
    print("=" * 80)
    print(f"Created: {OUTPUT_FILE}")
    print("Commands executed: 3")
    print("Output files created: 1")


if __name__ == "__main__":
    main()