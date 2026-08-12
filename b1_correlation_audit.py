from pathlib import Path
import subprocess


# ============================================================
# B1 CORRELATION AUDIT
#
# Purpose:
#   Trace the exact DecisionTrace identity through:
#
#   DecisionTrace
#       ↓
#   lifecycle trace
#       ↓
#   Layer 7 SIGNAL_GENERATED_EVENT
#       ↓
#   Layer 8 Risk / Allocation
#       ↓
#   Layer 9 Execution
#       ↓
#   POSITION_OPENED_EVENT
#       ↓
#   Layer 10 Outcome
#
# IMPORTANT:
#   This script is READ-ONLY.
#   It does NOT modify source files.
#   It does NOT commit or push.
# ============================================================

REPO_ROOT = Path(__file__).resolve().parent
OUTPUT_FILE = REPO_ROOT / "b1_correlation_audit_output.txt"


COMMANDS = [

    # ========================================================
    # 1. DecisionTrace definition + producer
    # ========================================================
    [
        "git", "grep", "-n", "-C", "15",
        "-E",
        "class DecisionTrace|DecisionTrace\\(|decision_trace",
        "--",
        "backend_v2/core",
        "backend_v2/layer19_capital",
    ],

    # ========================================================
    # 2. Lifecycle trace service
    # ========================================================
    [
        "git", "grep", "-n", "-C", "15",
        "-E",
        "trace_id_service|lifecycle_trace_id|current_id|new_trace|start_trace|create_trace",
        "--",
        "backend_v2",
    ],

    # ========================================================
    # 3. Layer 7 complete signal event construction
    # ========================================================
    [
        "git", "grep", "-n", "-C", "15",
        "-E",
        "SIGNAL_GENERATED_EVENT|decision_trace_id|decision_artifact_id|trace_id",
        "--",
        "backend_v2/layer7_signals",
    ],

    # ========================================================
    # 4. Layer 8 risk input/output + allocation
    # ========================================================
    [
        "git", "grep", "-n", "-C", "15",
        "-E",
        "SIGNAL_GENERATED_EVENT|RISK_APPROVED_EVENT|RISK_BLOCKED_EVENT|decision_trace_id|decision_artifact_id|trace_id|allocation",
        "--",
        "backend_v2/layer8_risk",
        "backend_v2/layer19_capital",
    ],

    # ========================================================
    # 5. Layer 9 execution creation
    # ========================================================
    [
        "git", "grep", "-n", "-C", "20",
        "-E",
        "execution_identity|execution_id|decision_trace_id|decision_artifact_id|trace_id|Execution\\(|EXECUTION_CREATED_EVENT",
        "--",
        "backend_v2/layer9_execution",
    ],

    # ========================================================
    # 6. Layer 9 position-opened event
    # ========================================================
    [
        "git", "grep", "-n", "-C", "20",
        "-E",
        "POSITION_OPENED_EVENT|event_payload|decision_trace_id|decision_artifact_id|execution_identity|trace_id",
        "--",
        "backend_v2/layer9_execution",
    ],

    # ========================================================
    # 7. Layer 10 outcome / prediction lineage
    # ========================================================
    [
        "git", "grep", "-n", "-C", "20",
        "-E",
        "POSITION_OPENED_EVENT|PREDICTION_EVALUATED_EVENT|decision_trace_id|decision_artifact_id|execution_identity|trace_id|prediction_id",
        "--",
        "backend_v2/layer10_outcomes",
    ],

    # ========================================================
    # 8. Search ALL event payload construction
    # ========================================================
    [
        "git", "grep", "-n", "-C", "10",
        "-E",
        "publish_threadsafe\\(|publish\\(|event_payload|payload = \\{",
        "--",
        "backend_v2/layer7_signals",
        "backend_v2/layer8_risk",
        "backend_v2/layer9_execution",
        "backend_v2/layer10_outcomes",
        "backend_v2/layer19_capital",
    ],

    # ========================================================
    # 9. Execution identity definition and persistence
    # ========================================================
    [
        "git", "grep", "-n", "-C", "20",
        "-E",
        "execution_identity|execution identity|execution_id",
        "--",
        "backend_v2",
    ],

    # ========================================================
    # 10. Allocation identity / CapitalAllocationResult
    # ========================================================
    [
        "git", "grep", "-n", "-C", "20",
        "-E",
        "CapitalAllocationResult|allocation_id|allocation_identity|decision_artifact_id|decision_trace_id|trace_id",
        "--",
        "backend_v2/layer8_risk",
        "backend_v2/layer19_capital",
    ],

    # ========================================================
    # 11. Existing B1 / lineage tests
    # ========================================================
    [
        "git", "grep", "-n", "-C", "12",
        "-E",
        "decision_trace_id|decision_artifact_id|lifecycle_trace_id|execution_identity|DecisionTrace|lineage|correlation",
        "--",
        "backend_v2/tests",
    ],

    # ========================================================
    # 12. Existing B2/B3/B6/B7 tests
    # ========================================================
    [
        "git", "grep", "-n", "-C", "10",
        "-E",
        "execution_identity|decision_trace_id|prediction_id|outcome|lifecycle|lineage",
        "--",
        "backend_v2/tests/test_phase2b_decision_trace.py",
        "backend_v2/tests/test_phase2c_b1_full_chain.py",
        "backend_v2/tests/test_phase2c_b6_outcome_runtime_wiring.py",
        "backend_v2/tests/test_phase2c_b5_entry_contract.py",
    ],

    # ========================================================
    # 13. Validators enforcing identity contracts
    # ========================================================
    [
        "git", "grep", "-n", "-C", "12",
        "-E",
        "decision_trace_id|decision_artifact_id|lifecycle_trace_id|execution_identity|trace_id|lineage",
        "--",
        "backend_v2/validation",
        "backend_v2/tests",
    ],
]


def run_command(command):
    """
    Execute one git command and capture stdout/stderr.

    Git grep returns:
        0 = matches found
        1 = no matches
        >1 = actual command error
    """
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
    print("=" * 100)
    print("B1 CORRELATION / LINEAGE FORENSIC AUDIT")
    print("=" * 100)
    print(f"Repository : {REPO_ROOT}")
    print(f"Output     : {OUTPUT_FILE}")
    print(f"Commands   : {len(COMMANDS)}")
    print()

    sections = []

    sections.append(
        "B1 CORRELATION / LINEAGE FORENSIC AUDIT\n"
        f"Repository: {REPO_ROOT}\n"
        "=" * 100
    )

    for index, command in enumerate(COMMANDS, start=1):

        command_text = " ".join(command)

        print(f"Running command {index} of {len(COMMANDS)}...")
        print(command_text)

        return_code, output = run_command(command)

        sections.append(
            "\n"
            + "=" * 100
            + "\n"
            + f"COMMAND {index}\n"
            + "=" * 100
            + "\n"
            + command_text
            + "\n\n"
            + f"EXIT CODE: {return_code}\n"
            + "-" * 100
            + "\n"
            + (output if output else "[NO OUTPUT]")
        )

        if return_code > 1:
            print(f"WARNING: command returned exit code {return_code}")

        print()

    # ========================================================
    # Add repository state at the end
    # ========================================================

    status_commands = [
        ["git", "status", "--short"],
        ["git", "log", "-5", "--oneline"],
        ["git", "diff", "--stat"],
    ]

    sections.append(
        "\n"
        + "=" * 100
        + "\n"
        + "REPOSITORY STATE\n"
        + "=" * 100
    )

    for command in status_commands:

        command_text = " ".join(command)

        return_code, output = run_command(command)

        sections.append(
            "\n"
            + "-" * 100
            + "\n"
            + command_text
            + "\n"
            + f"EXIT CODE: {return_code}\n"
            + "-" * 100
            + "\n"
            + (output if output else "[NO OUTPUT]")
        )

    OUTPUT_FILE.write_text(
        "\n".join(sections),
        encoding="utf-8",
    )

    print("=" * 100)
    print("B1 CORRELATION AUDIT COMPLETE")
    print("=" * 100)
    print(f"Created       : {OUTPUT_FILE}")
    print(f"Commands run  : {len(COMMANDS)}")
    print("Source files modified: 0")
    print("Commits made  : 0")
    print("Pushes made   : 0")


if __name__ == "__main__":
    main()