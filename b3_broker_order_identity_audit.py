from __future__ import annotations

import subprocess
from pathlib import Path


# ============================================================================
# B3 BROKER ORDER IDENTITY FORENSIC AUDIT
#
# Purpose
# -------
# Verify that broker-native order identities are:
#
#   1. Created/received only at the broker boundary.
#   2. Never used as execution_identity.
#   3. Never used as lifecycle trace_id.
#   4. Preserved on Execution / ExecutionResult.
#   5. Propagated through the position lifecycle where applicable.
#   6. Allowed to be None for rejected executions.
#   7. Never regenerated downstream.
#
#
# Identity model
# --------------
#
#   lifecycle trace_id
#       = correlation identity for one complete lifecycle
#
#   execution_identity
#       = identity for ONE execution attempt
#
#   broker_order_id
#       = broker-native order identity
#
#   exchange_order_id
#       = exchange/broker-exchange native identity
#
#   prediction_id
#       = prediction/outcome lifecycle key
#
#
# This script is READ-ONLY.
#
# It:
#   - does NOT modify source code
#   - does NOT run pytest
#   - does NOT modify tests
#   - does NOT commit
#   - does NOT push
#
# ============================================================================


REPO_ROOT = Path(__file__).resolve().parent

OUTPUT_FILE = (
    REPO_ROOT / "b3_broker_order_identity_audit_output.txt"
)


COMMANDS = [

    # ========================================================================
    # 1. Execution contract
    # ========================================================================

    [
        "git",
        "grep",
        "-n",
        "-C",
        "25",
        "-E",
        (
            "class Execution|"
            "execution_identity|"
            "broker_order_id|"
            "exchange_order_id|"
            "order_id"
        ),
        "--",
        "backend_v2/core/contracts",
    ],


    # ========================================================================
    # 2. ExecutionResult contract
    # ========================================================================

    [
        "git",
        "grep",
        "-n",
        "-C",
        "25",
        "-E",
        (
            "class ExecutionResult|"
            "execution_identity|"
            "broker_order_id|"
            "exchange_order_id|"
            "order_id"
        ),
        "--",
        "backend_v2/layer9_execution",
    ],


    # ========================================================================
    # 3. ExecutionEngine broker response handling
    # ========================================================================

    [
        "git",
        "grep",
        "-n",
        "-C",
        "35",
        "-E",
        (
            "class ExecutionEngine|"
            "broker_order_id|"
            "exchange_order_id|"
            "order_id|"
            "broker_response|"
            "execution_identity"
        ),
        "--",
        "backend_v2/layer9_execution/execution_engine.py",
    ],


    # ========================================================================
    # 4. BrokerRouter / broker adapter boundary
    # ========================================================================

    [
        "git",
        "grep",
        "-n",
        "-C",
        "30",
        "-E",
        (
            "BrokerRouter|"
            "place_order|"
            "submit_order|"
            "broker_order_id|"
            "exchange_order_id|"
            "order_id"
        ),
        "--",
        "backend_v2",
    ],


    # ========================================================================
    # 5. Zerodha / broker-native implementation
    # ========================================================================

    [
        "git",
        "grep",
        "-n",
        "-C",
        "30",
        "-E",
        (
            "order_id|"
            "broker_order_id|"
            "exchange_order_id|"
            "place_order|"
            "modify_order|"
            "cancel_order"
        ),
        "--",
        "backend_v2/broker",
        "backend_v2/layer9_execution",
    ],


    # ========================================================================
    # 6. ExecutionManager identity propagation
    # ========================================================================

    [
        "git",
        "grep",
        "-n",
        "-C",
        "35",
        "-E",
        (
            "ExecutionManager|"
            "execution_identity|"
            "broker_order_id|"
            "exchange_order_id|"
            "order_id|"
            "position_data"
        ),
        "--",
        "backend_v2/layer9_execution/execution_manager.py",
    ],


    # ========================================================================
    # 7. Position event construction
    # ========================================================================

    [
        "git",
        "grep",
        "-n",
        "-C",
        "35",
        "-E",
        (
            "POSITION_OPENED_EVENT|"
            "position_data|"
            "execution_identity|"
            "broker_order_id|"
            "exchange_order_id|"
            "order_id"
        ),
        "--",
        "backend_v2",
    ],


    # ========================================================================
    # 8. Position lifecycle
    # ========================================================================

    [
        "git",
        "grep",
        "-n",
        "-C",
        "30",
        "-E",
        (
            "position|"
            "broker_order_id|"
            "exchange_order_id|"
            "order_id|"
            "execution_identity"
        ),
        "--",
        "backend_v2/layer10_outcomes",
        "backend_v2/layer9_execution",
    ],


    # ========================================================================
    # 9. Prediction lifecycle
    # ========================================================================

    [
        "git",
        "grep",
        "-n",
        "-C",
        "30",
        "-E",
        (
            "PredictionLifecycleManager|"
            "prediction_id|"
            "execution_identity|"
            "broker_order_id|"
            "exchange_order_id|"
            "order_id"
        ),
        "--",
        "backend_v2",
    ],


    # ========================================================================
    # 10. Outcome lifecycle
    # ========================================================================

    [
        "git",
        "grep",
        "-n",
        "-C",
        "30",
        "-E",
        (
            "OutcomeRuntime|"
            "outcome|"
            "execution_identity|"
            "broker_order_id|"
            "exchange_order_id|"
            "order_id"
        ),
        "--",
        "backend_v2/layer10_outcomes",
    ],


    # ========================================================================
    # 11. Dangerous identity substitutions
    #
    # These are especially important.
    #
    # We want to detect things such as:
    #
    #   execution_identity = broker_order_id
    #   execution_identity = order_id
    #   trace_id = broker_order_id
    #
    # ========================================================================

    [
        "git",
        "grep",
        "-n",
        "-C",
        "10",
        "-E",
        (
            "execution_identity.*broker_order_id|"
            "broker_order_id.*execution_identity|"
            "execution_identity.*exchange_order_id|"
            "exchange_order_id.*execution_identity|"
            "execution_identity.*order_id|"
            "order_id.*execution_identity"
        ),
        "--",
        "backend_v2",
    ],


    # ========================================================================
    # 12. Dangerous trace substitution
    # ========================================================================

    [
        "git",
        "grep",
        "-n",
        "-C",
        "10",
        "-E",
        (
            "trace_id.*broker_order_id|"
            "broker_order_id.*trace_id|"
            "trace_id.*exchange_order_id|"
            "exchange_order_id.*trace_id|"
            "trace_id.*order_id|"
            "order_id.*trace_id"
        ),
        "--",
        "backend_v2",
    ],


    # ========================================================================
    # 13. Broker ID generation
    #
    # Broker IDs should normally come from the broker response.
    # Search for local generation / UUID fabrication.
    # ========================================================================

    [
        "git",
        "grep",
        "-n",
        "-C",
        "15",
        "-E",
        (
            "broker_order_id.*uuid|"
            "uuid.*broker_order_id|"
            "exchange_order_id.*uuid|"
            "uuid.*exchange_order_id|"
            "order_id.*uuid|"
            "uuid.*order_id"
        ),
        "--",
        "backend_v2",
    ],


    # ========================================================================
    # 14. Rejection behavior
    #
    # Rejected execution:
    #
    #   execution_identity != None
    #   broker_order_id may be None
    #   exchange_order_id may be None
    #
    # ========================================================================

    [
        "git",
        "grep",
        "-n",
        "-C",
        "25",
        "-E",
        (
            "_build_rejected|"
            "REJECTED|"
            "rejection_reason|"
            "broker_order_id|"
            "execution_identity"
        ),
        "--",
        "backend_v2/layer9_execution",
    ],


    # ========================================================================
    # 15. Tests covering broker identity
    # ========================================================================

    [
        "git",
        "grep",
        "-n",
        "-C",
        "20",
        "-E",
        (
            "broker_order_id|"
            "exchange_order_id|"
            "order_id|"
            "execution_identity"
        ),
        "--",
        "backend_v2/tests",
    ],


    # ========================================================================
    # 16. Tests specifically covering identity separation
    # ========================================================================

    [
        "git",
        "grep",
        "-n",
        "-C",
        "25",
        "-E",
        (
            "identity.*separation|"
            "distinct.*identity|"
            "execution_identity.*order_id|"
            "order_id.*execution_identity|"
            "broker.*identity"
        ),
        "--",
        "backend_v2/tests",
    ],


    # ========================================================================
    # 17. Event payload serialization
    # ========================================================================

    [
        "git",
        "grep",
        "-n",
        "-C",
        "25",
        "-E",
        (
            "to_dict|"
            "asdict|"
            "payload|"
            "broker_order_id|"
            "exchange_order_id|"
            "execution_identity"
        ),
        "--",
        "backend_v2",
    ],


    # ========================================================================
    # 18. Validators
    # ========================================================================

    [
        "git",
        "grep",
        "-n",
        "-C",
        "20",
        "-E",
        (
            "broker_order_id|"
            "exchange_order_id|"
            "execution_identity|"
            "order_id|"
            "identity"
        ),
        "--",
        "backend_v2/validation",
    ],


    # ========================================================================
    # 19. Persistence / database
    # ========================================================================

    [
        "git",
        "grep",
        "-n",
        "-C",
        "20",
        "-E",
        (
            "broker_order_id|"
            "exchange_order_id|"
            "execution_identity|"
            "order_id"
        ),
        "--",
        "backend_v2/storage",
    ],


    # ========================================================================
    # 20. Full repository identity map
    # ========================================================================

    [
        "git",
        "grep",
        "-n",
        "-E",
        (
            "execution_identity|"
            "broker_order_id|"
            "exchange_order_id|"
            "order_id"
        ),
        "--",
        "backend_v2",
    ],
]


def run_command(command: list[str]) -> tuple[int, str]:
    """
    Execute one forensic command.

    git grep:
        0 = matches found
        1 = no matches
        >1 = command/error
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


def main() -> None:

    print("=" * 100)
    print("B3 BROKER ORDER IDENTITY FORENSIC AUDIT")
    print("=" * 100)

    print(f"Repository : {REPO_ROOT}")
    print(f"Output     : {OUTPUT_FILE}")
    print(f"Commands   : {len(COMMANDS)}")
    print()

    sections: list[str] = []

    sections.append(
        "\n".join(
            [
                "B3 BROKER ORDER IDENTITY FORENSIC AUDIT",
                f"Repository: {REPO_ROOT}",
                "=" * 100,
                "",
                "Identity model:",
                "",
                "lifecycle trace_id",
                "    = lifecycle correlation identity",
                "",
                "execution_identity",
                "    = one execution-attempt identity",
                "",
                "broker_order_id",
                "    = broker-native order identity",
                "",
                "exchange_order_id",
                "    = exchange-native order identity",
                "",
                "prediction_id",
                "    = prediction/outcome lifecycle identity",
            ]
        )
    )

    for index, command in enumerate(COMMANDS, start=1):

        command_text = " ".join(command)

        print(
            f"[{index:02d}/{len(COMMANDS):02d}] "
            f"{command_text}"
        )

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

    # ========================================================================
    # Repository state
    # ========================================================================

    sections.append(
        "\n"
        + "=" * 100
        + "\n"
        + "REPOSITORY STATE"
        + "\n"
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

    print()
    print("=" * 100)
    print("B3 BROKER ORDER IDENTITY FORENSIC AUDIT COMPLETE")
    print("=" * 100)

    print(f"Output created : {OUTPUT_FILE}")
    print(f"Commands run   : {len(COMMANDS)}")
    print("Source modified: NO")
    print("Tests executed : NO")
    print("Commit created : NO")
    print("Push performed : NO")


if __name__ == "__main__":
    main()