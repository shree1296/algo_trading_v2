from pathlib import Path
import subprocess

# Repository = directory where this script is placed
REPO_ROOT = Path(__file__).resolve().parent

# Single output file containing results of all 3 commands
OUTPUT_FILE = REPO_ROOT / "b1_lineage_audit_output.txt"

COMMANDS = [
    # 1. DecisionTrace / artifact identity across B1 layers
    [
        "git", "grep", "-n", "-C", "8",
        "-E", "decision_trace_id|decision_artifact_id",
        "--",
        "backend_v2/layer7_signals",
        "backend_v2/layer8_risk",
        "backend_v2/layer9_execution",
        "backend_v2/layer10_outcomes",
        "backend_v2/layer19_capital",
    ],

    # 2. Live event flow across B1 layers
    [
        "git", "grep", "-n", "-C", "8",
        "-E", "SIGNAL_GENERATED_EVENT|POSITION_OPENED_EVENT|EXECUTION",
        "--",
        "backend_v2/layer7_signals",
        "backend_v2/layer8_risk",
        "backend_v2/layer9_execution",
        "backend_v2/layer10_outcomes",
    ],

    # 3. B1-related tests
    [
        "git", "grep", "-n", "-C", "8",
        "-E", "decision_trace_id",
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
    print("Starting B1 lineage audit...")
    print(f"Repository: {REPO_ROOT}")
    print()

    output_sections = []

    output_sections.append(
        "B1 DECISIONTRACE / LIVE TRACE LINEAGE AUDIT\n"
        f"Repository: {REPO_ROOT}\n"
        "=" * 100
        "\n"
    )

    for number, command in enumerate(COMMANDS, start=1):

        command_text = " ".join(command)

        print(f"Running command {number}/3...")
        print(command_text)

        return_code, output = run_command(command)

        section = (
            "\n"
            + "=" * 100
            + f"\nCOMMAND {number}\n"
            + "=" * 100
            + "\n"
            + command_text
            + "\n\n"
            + f"EXIT CODE: {return_code}\n"
            + "-" * 100
            + "\n"
            + (output if output else "[NO OUTPUT]")
            + "\n"
        )

        output_sections.append(section)

        print(f"Completed command {number} with exit code {return_code}")
        print()

    # Write ALL THREE command outputs into ONE TXT file
    OUTPUT_FILE.write_text(
        "\n".join(output_sections),
        encoding="utf-8",
    )

    print("=" * 100)
    print("B1 AUDIT COMPLETE")
    print("=" * 100)
    print(f"Output file:")
    print(OUTPUT_FILE)
    print()
    print("Commands executed: 3")
    print("Output files created: 1")


if __name__ == "__main__":
    main()