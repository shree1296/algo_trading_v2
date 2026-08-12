from __future__ import annotations

import subprocess
from pathlib import Path


# ============================================================================
# PHASE 2C — B5 LIVE DECISIONTRACE CARRIER FORENSIC AUDIT
#
# PURPOSE
# -------
# Identify the exact missing propagation point for:
#
#     DecisionTrace.trace_id
#                 |
#                 v
#         decision_trace_id
#                 |
#                 v
#       live decision payload
#                 |
#                 v
#          ExecutionResult
#                 |
#                 v
#       Prediction lifecycle
#                 |
#                 v
#            Outcome
#                 |
#                 v
#        Learning Dataset
#
#
# IMPORTANT
# ---------
# THIS SCRIPT IS READ-ONLY.
#
# It does NOT:
#   - modify production code
#   - modify tests
#   - modify JSON/database state
#   - execute pytest
#   - create commits
#   - push anything
#
#
# B5 ARCHITECTURAL CONTRACT
# -------------------------
#
# 1. EVEngine is the SOLE DecisionTrace producer.
# 2. DecisionTrace.trace_id is the artifact identity.
# 3. trace_id_service.trace_id is lifecycle identity.
# 4. execution_identity is execution-attempt identity.
# 5. prediction_id is Prediction/Outcome identity.
# 6. decision_trace_id is the explicit reference to the DecisionTrace.
#
# NEVER collapse these identities.
#
#
# FORBIDDEN
# ---------
#
# DecisionTrace lookup through:
#   - lifecycle trace
#   - candidate_id
#   - opportunity_id
#   - prediction_id
#   - order_id
#   - timestamps
#   - symbol/name matching
#   - value matching
#
#
# REQUIRED B5 CARRIER
# -------------------
#
# The exact DecisionTrace.trace_id must be copied from the artifact produced
# by EVEngine into the live decision carrier.
#
# Learning must NEVER reconstruct the DecisionTrace.
#
# ============================================================================
#


REPO_ROOT = Path(__file__).resolve().parent

OUTPUT_FILE = REPO_ROOT / "b5_live_decisiontrace_carrier_audit_output.txt"


COMMANDS: list[list[str]] = [

    # ========================================================================
    # B5 ARCHITECTURE SPECIFICATION
    # ========================================================================

    [
        "git",
        "grep",
        "-n",
        "-C",
        "35",
        "-E",
        (
            "DecisionTrace authoritative|"
            "EVEngine.*SOLE|"
            "decision_trace_id|"
            "reference-carrier|"
            "B3.*PARTIAL|"
            "B5 REMEDIATION"
        ),
        "--",
        "PHASE2C_B5_ARCHITECTURE_DECISION.md",
    ],


    # ========================================================================
    # DECISIONTRACE DEFINITION
    # ========================================================================

    [
        "git",
        "grep",
        "-n",
        "-C",
        "45",
        "-E",
        (
            "class DecisionTrace|"
            "DecisionTrace\\(|"
            "trace_id|"
            "lifecycle_trace_id|"
            "outcome_reference"
        ),
        "--",
        "backend_v2/layer19_capital/decision_trace.py",
    ],


    # ========================================================================
    # EV ENGINE — SOLE PRODUCER
    # ========================================================================

    [
        "git",
        "grep",
        "-n",
        "-C",
        "60",
        "-E",
        (
            "class EVEngine|"
            "DecisionTrace|"
            "compute_ev|"
            "trace_id|"
            "lifecycle_trace_id"
        ),
        "--",
        "backend_v2",
    ],


    # ========================================================================
    # ALL DECISIONTRACE CREATION SITES
    #
    # Critical:
    # There should be one authoritative producer.
    # ========================================================================

    [
        "git",
        "grep",
        "-n",
        "-C",
        "20",
        "DecisionTrace(",
        "--",
        "backend_v2",
    ],


    # ========================================================================
    # ALL DECISIONTRACE IMPORTS
    # ========================================================================

    [
        "git",
        "grep",
        "-n",
        "-C",
        "15",
        "-E",
        (
            "from .*decision_trace import|"
            "import .*decision_trace|"
            "DecisionTrace"
        ),
        "--",
        "backend_v2",
    ],


    # ========================================================================
    # EV RESULT / RETURN CONTRACT
    # ========================================================================

    [
        "git",
        "grep",
        "-n",
        "-C",
        "50",
        "-E",
        (
            "compute_ev|"
            "return.*DecisionTrace|"
            "decision_trace|"
            "trace_id"
        ),
        "--",
        "backend_v2/layer19_capital",
    ],


    # ========================================================================
    # CAPITAL ENGINE
    #
    # Architecture audit previously identified this as critical.
    # ========================================================================

    [
        "git",
        "grep",
        "-n",
        "-C",
        "60",
        "-E",
        (
            "class CapitalEngine|"
            "def allocate|"
            "allocate\\(|"
            "DecisionTrace|"
            "compute_ev|"
            "decision_trace_id|"
            "trace_id"
        ),
        "--",
        "backend_v2/layer19_capital",
    ],


    # ========================================================================
    # CAPITAL ENGINE — CHECK WHETHER EV IS ACTUALLY INVOKED
    # ========================================================================

    [
        "git",
        "grep",
        "-n",
        "-C",
        "40",
        "-E",
        (
            "EVEngine|"
            "compute_ev|"
            "ev_engine|"
            "DecisionTrace"
        ),
        "--",
        "backend_v2/layer19_capital/capital_engine.py",
    ],


    # ========================================================================
    # LIVE DECISION PAYLOAD
    # ========================================================================

    [
        "git",
        "grep",
        "-n",
        "-C",
        "45",
        "-E",
        (
            "decision_trace_id|"
            "DecisionTrace|"
            "trace_id|"
            "decision_payload|"
            "decision"
        ),
        "--",
        "backend_v2",
    ],


    # ========================================================================
    # EXECUTION RESULT
    # ========================================================================

    [
        "git",
        "grep",
        "-n",
        "-C",
        "60",
        "-E",
        (
            "class ExecutionResult|"
            "ExecutionResult\\(|"
            "execution_identity|"
            "decision_trace_id|"
            "trace_id"
        ),
        "--",
        "backend_v2",
    ],


    # ========================================================================
    # EXECUTION MANAGER
    # ========================================================================

    [
        "git",
        "grep",
        "-n",
        "-C",
        "60",
        "-E",
        (
            "execution_identity|"
            "decision_trace_id|"
            "trace_id|"
            "POSITION_OPENED_EVENT|"
            "TRADE_EXECUTED_EVENT|"
            "ExecutionResult"
        ),
        "--",
        "backend_v2",
    ],


    # ========================================================================
    # POSITION OPENED EVENT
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
            "position_opened|"
            "decision_trace_id|"
            "execution_identity"
        ),
        "--",
        "backend_v2",
    ],


    # ========================================================================
    # TRADE EXECUTED EVENT
    # ========================================================================

    [
        "git",
        "grep",
        "-n",
        "-C",
        "35",
        "-E",
        (
            "TRADE_EXECUTED_EVENT|"
            "decision_trace_id|"
            "execution_identity|"
            "trace_id"
        ),
        "--",
        "backend_v2",
    ],


    # ========================================================================
    # PREDICTION CREATION
    # ========================================================================

    [
        "git",
        "grep",
        "-n",
        "-C",
        "55",
        "-E",
        (
            "create_prediction|"
            "PredictionLifecycleManager|"
            "decision_trace_id|"
            "execution_identity|"
            "trace_id"
        ),
        "--",
        "backend_v2/layer10_outcomes",
    ],


    # ========================================================================
    # PREDICTION RECORD MODEL / CONTRACT
    # ========================================================================

    [
        "git",
        "grep",
        "-n",
        "-C",
        "40",
        "-E",
        (
            "decision_trace_id|"
            "trace_id|"
            "execution_identity|"
            "prediction_id"
        ),
        "--",
        "backend_v2/layer10_outcomes/prediction_lifecycle_manager.py",
    ],


    # ========================================================================
    # OUTCOME RUNTIME
    # ========================================================================

    [
        "git",
        "grep",
        "-n",
        "-C",
        "55",
        "-E",
        (
            "decision_trace_id|"
            "stored_prediction|"
            "get_prediction|"
            "PREDICTION_EVALUATED_EVENT|"
            "LearningDatasetBuilder"
        ),
        "--",
        "backend_v2/layer10_outcomes/outcome_runtime.py",
    ],


    # ========================================================================
    # LEARNING DATASET BUILDER
    # ========================================================================

    [
        "git",
        "grep",
        "-n",
        "-C",
        "70",
        "-E",
        (
            "class LearningDatasetBuilder|"
            "def build|"
            "decision_trace_id|"
            "resolver|"
            "resolve|"
            "DecisionTrace|"
            "decision_reference"
        ),
        "--",
        "backend_v2/layer10_outcomes/learning_dataset_builder.py",
    ],


    # ========================================================================
    # EV REPOSITORY / DECISIONTRACE RESOLVER
    # ========================================================================

    [
        "git",
        "grep",
        "-n",
        "-C",
        "50",
        "-E",
        (
            "get_decision_trace|"
            "decision_trace_id|"
            "trace_id|"
            "DecisionTrace"
        ),
        "--",
        "backend_v2",
    ],


    # ========================================================================
    # RESOLUTION CONTRACT
    #
    # Must be:
    #
    # 1 artifact -> return
    # 0 artifacts -> incomplete/quarantine
    # >1 artifacts -> integrity failure
    # ========================================================================

    [
        "git",
        "grep",
        "-n",
        "-C",
        "30",
        "-E",
        (
            "exact artifact|"
            "0/1|"
            "UNRESOLVED|"
            "INCOMPLETE|"
            "INTEGRITY FAILURE|"
            "never choose arbitrarily"
        ),
        "--",
        "backend_v2",
    ],


    # ========================================================================
    # LIVE SCANNER / DECISION ORIGIN
    #
    # Find the actual origin of a production decision.
    # ========================================================================

    [
        "git",
        "grep",
        "-n",
        "-C",
        "50",
        "-E",
        (
            "ScannerManager|"
            "scan\\(|"
            "decision|"
            "candidate_id|"
            "brain_score|"
            "confidence|"
            "probability"
        ),
        "--",
        "backend_v2",
    ],


    # ========================================================================
    # TRACE ID SERVICE
    #
    # Ensure lifecycle trace is NOT accidentally used as artifact identity.
    # ========================================================================

    [
        "git",
        "grep",
        "-n",
        "-C",
        "40",
        "-E",
        (
            "trace_id_service|"
            "current_id|"
            "next_id|"
            "trace_id"
        ),
        "--",
        "backend_v2",
    ],


    # ========================================================================
    # FORBIDDEN INFERENCE PATTERNS
    # ========================================================================

    [
        "git",
        "grep",
        "-n",
        "-C",
        "20",
        "-E",
        (
            "candidate_id.*decision_trace|"
            "opportunity_id.*decision_trace|"
            "prediction_id.*decision_trace|"
            "order_id.*decision_trace|"
            "timestamp.*decision_trace|"
            "symbol.*decision_trace|"
            "name.*decision_trace"
        ),
        "--",
        "backend_v2",
    ],


    # ========================================================================
    # EXISTING B1 TESTS — DECISIONTRACE UNIQUENESS / LIVE TRACE
    # ========================================================================

    [
        "git",
        "grep",
        "-n",
        "-C",
        "35",
        "-E",
        (
            "DecisionTrace|"
            "trace_id|"
            "lifecycle_trace_id|"
            "distinct|"
            "unique"
        ),
        "--",
        "backend_v2/tests",
    ],


    # ========================================================================
    # EXISTING B5 TESTS / VALIDATORS
    # ========================================================================

    [
        "git",
        "grep",
        "-n",
        "-C",
        "35",
        "-E",
        (
            "B5-|"
            "B5\\.A|"
            "B5\\.D|"
            "B5\\.E|"
            "decision_trace_id"
        ),
        "--",
        "backend_v2/tests",
    ],


    # ========================================================================
    # GOVERNANCE VALIDATOR
    # ========================================================================

    [
        "git",
        "grep",
        "-n",
        "-C",
        "40",
        "-E",
        (
            "DecisionTrace|"
            "decision_trace_id|"
            "frozen|"
            "immutable|"
            "producer"
        ),
        "--",
        "backend_v2/governance/validators",
    ],


    # ========================================================================
    # PREDICTIONS JSON — EXISTING LIVE RECORDS
    #
    # Read-only inspection of whether current records actually contain the
    # reference.
    # ========================================================================

    [
        "git",
        "grep",
        "-n",
        "-C",
        "12",
        "decision_trace_id",
        "--",
        "backend_v2/storage/predictions.json",
    ],


    # ========================================================================
    # GIT HISTORY — B5 CHANGES
    # ========================================================================

    [
        "git",
        "log",
        "--oneline",
        "--decorate",
        "-20",
        "--all",
        "--",
        "backend_v2",
        "PHASE2C_B5_ARCHITECTURE_DECISION.md",
    ],


    # ========================================================================
    # B5-RELATED COMMITS
    # ========================================================================

    [
        "git",
        "show",
        "--stat",
        "--oneline",
        "a9d4da6",
    ],

    [
        "git",
        "show",
        "--stat",
        "--oneline",
        "920e2eb",
    ],

    [
        "git",
        "show",
        "--stat",
        "--oneline",
        "a18c800",
    ],
]


def run_command(command: list[str]) -> tuple[int, str]:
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
    print("PHASE 2C — B5 LIVE DECISIONTRACE CARRIER FORENSIC AUDIT")
    print("=" * 100)

    print(f"Repository : {REPO_ROOT}")
    print(f"Output     : {OUTPUT_FILE}")
    print(f"Commands   : {len(COMMANDS)}")
    print()

    sections: list[str] = []

    sections.append(
        """
PHASE 2C — B5 LIVE DECISIONTRACE CARRIER FORENSIC AUDIT

ARCHITECTURAL CONTRACT
======================

DecisionTrace.trace_id
        |
        v
decision_trace_id
        |
        v
live decision payload
        |
        v
ExecutionResult
        |
        v
Prediction
        |
        v
Outcome
        |
        v
LearningDatasetRecord


IDENTITIES
==========

DecisionTrace.trace_id
    = Decision artifact identity

DecisionTrace.lifecycle_trace_id
    = optional lifecycle association

trace_id_service.trace_id
    = canonical lifecycle identity

execution_identity
    = execution-attempt identity

prediction_id
    = Prediction/Outcome identity

decision_trace_id
    = explicit DecisionTrace reference


B5 RULE
=======

EVEngine remains the SOLE DecisionTrace producer.

Learning MUST consume the authoritative DecisionTrace.

Learning MUST NOT reconstruct DecisionTrace.

DecisionTrace MUST NOT be inferred from:

    candidate_id
    opportunity_id
    prediction_id
    order_id
    timestamps
    symbol/name matching
    value matching


RESOLUTION
==========

Exactly 1 artifact
    -> return artifact

0 artifacts
    -> INCOMPLETE / UNRESOLVED

>1 artifacts
    -> INTEGRITY FAILURE

NEVER choose arbitrarily.
"""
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

    for command in [
        ["git", "status", "--short"],
        ["git", "log", "-10", "--oneline"],
        ["git", "diff", "--stat"],
    ]:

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
    print("B5 LIVE DECISIONTRACE CARRIER FORENSIC AUDIT COMPLETE")
    print("=" * 100)

    print(f"Output created : {OUTPUT_FILE}")
    print(f"Commands run   : {len(COMMANDS)}")
    print("Source modified : NO")
    print("Tests executed  : NO")
    print("Database changed: NO")
    print("Commit created  : NO")
    print("Push performed  : NO")


if __name__ == "__main__":
    main()