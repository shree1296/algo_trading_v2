from pathlib import Path
import subprocess


# ============================================================
# B2 EXECUTION IDENTITY FORENSIC AUDIT
#
# Purpose:
#   Prove that execution_identity is:
#
#   1. Created exactly once at the authoritative execution
#      boundary.
#
#   2. Distinct from:
#        - lifecycle trace_id
#        - DecisionTrace.trace_id
#        - broker order_id
#        - broker_order_id
#        - exchange_order_id
#
#   3. Propagated through:
#
#        Risk
#          ↓
#        Capital Allocation
#          ↓
#        ExecutionManager
#          ↓
#        ExecutionEngine
#          ↓
#        Execution
#          ↓
#        POSITION_OPENED_EVENT
#          ↓
#        Prediction
#          ↓
#        Outcome
#
# This script is READ-ONLY.
# It does NOT modify source code.
# It does NOT run tests.
# It does NOT commit or push.
# ============================================================


REPO_ROOT = Path(__file__).resolve().parent

OUTPUT_FILE = (
    REPO_ROOT / "b2_execution_identity_audit_output.txt"
)


COMMANDS = [

    # ========================================================
    # 1. Canonical Execution contract
    # ========================================================
    [
        "git", "grep", "-n", "-C", "20",
        "-E",
        "class Execution|execution_identity|trace_id|order_id|broker_order_id|exchange_order_id",
        "--",
        "backend_v2/core/contracts",
    ],

    # ========================================================
    # 2. Execution identity generation
    # ========================================================
    [
        "git", "grep", "-n", "-C", "25",
        "-E",
        "execution_identity.*uuid|uuid.*execution_identity|execution_identity.*uuid4|execution_identity.*generate|generate.*execution_identity",
        "--",
        "backend_v2",
    ],

    # ========================================================
    # 3. ExecutionEngine authoritative boundary
    # ========================================================
    [
        "git", "grep", "-n", "-C", "30",
        "-E",
        "class ExecutionEngine|def execute\\(|execution_identity|Execution\\(",
        "--",
        "backend_v2/layer9_execution",
        "backend_v2/core",
    ],

    # ========================================================
    # 4. ExecutionManager propagation
    # ========================================================
    [
        "git", "grep", "-n", "-C", "25",
        "-E",
        "ExecutionManager|execution_identity|trace_id|ExecutionEngine|execute\\(",
        "--",
        "backend_v2/layer9_execution",
    ],

    # ========================================================
    # 5. Risk → Allocation propagation
    # ========================================================
    [
        "git", "grep", "-n", "-C", "25",
        "-E",
        "CapitalAllocationResult|allocation|trace_id|decision_trace_id|execution_identity",
        "--",
        "backend_v2/layer8_risk",
        "backend_v2/layer19_capital",
    ],

    # ========================================================
    # 6. Allocation → Execution propagation
    # ========================================================
    [
        "git", "grep", "-n", "-C", "30",
        "-E",
        "CapitalAllocationResult|allocation_result|trace_id|execution_identity|ExecutionEngine|ExecutionManager",
        "--",
        "backend_v2/layer19_capital",
        "backend_v2/layer9_execution",
    ],

    # ========================================================
    # 7. POSITION_OPENED_EVENT construction
    # ========================================================
    [
        "git", "grep", "-n", "-C", "30",
        "-E",
        "POSITION_OPENED_EVENT|position_data|execution_identity|trace_id|order_id",
        "--",
        "backend_v2/layer9_execution",
    ],

    # ========================================================
    # 8. Prediction lifecycle propagation
    # ========================================================
    [
        "git", "grep", "-n", "-C", "30",
        "-E",
        "PredictionLifecycleManager|prediction_id|execution_identity|trace_id|POSITION_OPENED_EVENT",
        "--",
        "backend_v2",
    ],

    # ========================================================
    # 9. Outcome propagation
    # ========================================================
    [
        "git", "grep", "-n", "-C", "30",
        "-E",
        "execution_identity|prediction_id|trace_id|outcome|POSITION_OPENED_EVENT|PREDICTION_EVALUATED_EVENT",
        "--",
        "backend_v2/layer10_outcomes",
    ],

    # ========================================================
    # 10. Search for duplicate execution identity generation
    # ========================================================
    [
        "git", "grep", "-n",
        "-E",
        "execution_identity\\s*=|execution_identity\\s*:",
        "--",
        "backend_v2",
    ],

    # ========================================================
    # 11. Search for dangerous identity substitution
    #
    # These patterns can indicate that execution_identity is
    # being inferred from another identity.
    # ========================================================
    [
        "git", "grep", "-n", "-C", "8",
        "-E",
        "execution_identity.*trace_id|execution_identity.*order_id|execution_identity.*broker_order_id|execution_identity.*exchange_order_id|trace_id.*execution_identity",
        "--",
        "backend_v2",
    ],

    # ========================================================
    # 12. Tests specifically validating B2
    # ========================================================
    [
        "git", "grep", "-n", "-C", "15",
        "-E",
        "execution_identity|execution identity|one execution attempt|authoritative.*execution",
        "--",
        "backend_v2/tests",
    ],

    # ========================================================
    # 13. B1/B2 integration tests
    # ========================================================
    [
        "git", "grep", "-n", "-C", "15",
        "-E",
        "test_phase2c_b1|test_phase2c_b2|execution_identity|trace_id",
        "--",
        "backend_v2/tests",
    ],

    # ========================================================
    # 14. Validators
    # ========================================================
    [
        "git", "grep", "-n", "-C", "15",
        "-E",
        "execution_identity|trace_id|order_id|lineage|identity",
        "--",
        "backend_v2/validation",
        "backend_v2/tests",
    ],

    # ========================================================
    # 15. Serialization / event payload identity
    # ========================================================
    [
        "git", "grep", "-n", "-C", "20",
        "-E",
        "execution_identity|to_dict\\(|asdict\\(|event_payload|payload",
        "--",
        "backend_v2/layer9_execution",
        "backend_v2/layer10_outcomes",
        "backend_v2/core/contracts",
    ],
]


def run_command(command):
    """
    Execute command and capture output.

    git grep:
        0 = matches found
        1 = no matches
        >1 = actual error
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
    print("B2 EXECUTION IDENTITY FORENSIC AUDIT")
    print("=" * 100)

    print(f"Repository : {REPO_ROOT}")
    print(f"Output     : {OUTPUT_FILE}")
    print(f"Commands   : {len(COMMANDS)}")
    print()

    sections = []

    sections.append(
        "B2 EXECUTION IDENTITY FORENSIC AUDIT\n"
        f"Repository: {REPO_ROOT}\n"
        "=" * 100
    )

    for index, command in enumerate(COMMANDS, start=1):

        command_text = " ".join(command)

        print(
            f"Running command {index} of "
            f"{len(COMMANDS)}..."
        )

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
            + (
                output
                if output
                else "[NO OUTPUT]"
            )
        )

        if return_code > 1:
            print(
                f"WARNING: command returned "
                f"exit code {return_code}"
            )

        print()

    # ========================================================
    # Repository state
    # ========================================================

    sections.append(
        "\n"
        + "=" * 100
        + "\n"
        + "REPOSITORY STATE\n"
        + "=" * 100
    )

    status_commands = [
        ["git", "status", "--short"],
        ["git", "log", "-5", "--oneline"],
        ["git", "diff", "--stat"],
    ]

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
            + (
                output
                if output
                else "[NO OUTPUT]"
            )
        )

    OUTPUT_FILE.write_text(
        "\n".join(sections),
        encoding="utf-8",
    )

    print("=" * 100)
    print("B2 EXECUTION IDENTITY AUDIT COMPLETE")
    print("=" * 100)

    print(f"Created      : {OUTPUT_FILE}")
    print(f"Commands run : {len(COMMANDS)}")
    print("Source files modified: 0")
    print("Tests executed: 0")
    print("Commits made : 0")
    print("Pushes made  : 0")


if __name__ == "__main__":
    main()