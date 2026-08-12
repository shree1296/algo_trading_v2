from __future__ import annotations

import subprocess
from pathlib import Path


# ============================================================================
# B4 — LEARNING DATASET RUNTIME FORENSIC AUDIT
#
# Purpose
# -------
# Verify that the learning dataset is produced through the REAL production
# runtime path and that canonical lineage identities are preserved.
#
#
# Required runtime path
# ---------------------
#
# PREDICTION_EVALUATED_EVENT
#          |
#          v
# OutcomeRuntime._handle_event
#          |
#          v
# _build_and_persist_dataset_row
#          |
#          v
# PredictionLifecycleManager.get_prediction(prediction_id)
#          |
#          v
# LearningDatasetBuilder.build()
#          |
#          v
# DatasetRepository.save_dataset_row()
#
#
# B4 identity invariant
# ---------------------
#
# trace_id
#     = lifecycle identity
#
# execution_identity
#     = exact execution-attempt identity
#
# prediction_id
#     = prediction lifecycle identity
#
# decision_trace_id
#     = exact DecisionTrace artifact identity
#
# These identities MUST remain distinct.
#
#
# B4 requirements
# ---------------
#
# B4.T1  Runtime reachability
#        PREDICTION_EVALUATED_EVENT must actually reach the builder.
#
# B4.T2  Authoritative prediction
#        Dataset row must use persisted Prediction + evaluation result.
#
# B4.T3  Lineage preservation
#        trace_id, execution_identity, prediction_id and decision_trace_id
#        must not be reconstructed from unrelated fields.
#
# B4.T4  Idempotency
#        Duplicate PREDICTION_EVALUATED_EVENT must not create duplicate
#        learning dataset rows.
#
# B4.T5  Learning transition
#        Successfully persisted dataset should transition prediction to
#        LEARNED.
#
# B4.T6  Failure safety
#        Builder/repository failure must not falsely mark a prediction LEARNED.
#
#
# This script is READ-ONLY.
#
# It does NOT:
#   - modify source code
#   - modify tests
#   - execute pytest
#   - modify database
#   - create commits
#   - push code
#
# ============================================================================


REPO_ROOT = Path(__file__).resolve().parent

OUTPUT_FILE = (
    REPO_ROOT / "b4_learning_dataset_runtime_audit_output.txt"
)


COMMANDS = [

    # ========================================================================
    # 1. Existing B4 tests
    # ========================================================================

    [
        "git",
        "grep",
        "-n",
        "-C",
        "35",
        "-E",
        (
            "Phase 2C \\(B4\\)|"
            "B4\\.T1|"
            "B4\\.T2|"
            "B4\\.T3|"
            "B4\\.T4|"
            "B4\\.T5|"
            "B4\\.T6"
        ),
        "--",
        "backend_v2/tests/test_phase2c_b4_learning_dataset_runtime.py",
    ],


    # ========================================================================
    # 2. OutcomeRuntime event entry point
    # ========================================================================

    [
        "git",
        "grep",
        "-n",
        "-C",
        "45",
        "-E",
        (
            "PREDICTION_EVALUATED_EVENT|"
            "_handle_event|"
            "_build_and_persist_dataset_row|"
            "LearningDatasetBuilder|"
            "dataset_repository"
        ),
        "--",
        "backend_v2/layer10_outcomes/outcome_runtime.py",
    ],


    # ========================================================================
    # 3. Prediction retrieval
    # ========================================================================

    [
        "git",
        "grep",
        "-n",
        "-C",
        "30",
        "-E",
        (
            "get_prediction|"
            "prediction_id|"
            "PredictionLifecycleManager|"
            "prediction"
        ),
        "--",
        "backend_v2/layer10_outcomes/prediction_lifecycle_manager.py",
    ],


    # ========================================================================
    # 4. LearningDatasetBuilder
    # ========================================================================

    [
        "git",
        "grep",
        "-n",
        "-C",
        "45",
        "-E",
        (
            "class LearningDatasetBuilder|"
            "def build|"
            "prediction_id|"
            "trace_id|"
            "execution_identity|"
            "decision_trace_id"
        ),
        "--",
        "backend_v2",
    ],


    # ========================================================================
    # 5. Dataset repository
    # ========================================================================

    [
        "git",
        "grep",
        "-n",
        "-C",
        "35",
        "-E",
        (
            "save_dataset_row|"
            "dataset_row|"
            "learning_status|"
            "LEARNED|"
            "prediction_id"
        ),
        "--",
        "backend_v2",
    ],


    # ========================================================================
    # 6. DecisionTrace identity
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
            "decision_trace_id|"
            "lifecycle_trace_id|"
            "trace_id"
        ),
        "--",
        "backend_v2",
    ],


    # ========================================================================
    # 7. Prediction identity propagation
    # ========================================================================

    [
        "git",
        "grep",
        "-n",
        "-C",
        "35",
        "-E",
        (
            "prediction_id|"
            "trace_id|"
            "execution_identity|"
            "decision_trace_id"
        ),
        "--",
        "backend_v2/layer10_outcomes/prediction_lifecycle_manager.py",
    ],


    # ========================================================================
    # 8. Outcome identity propagation
    # ========================================================================

    [
        "git",
        "grep",
        "-n",
        "-C",
        "35",
        "-E",
        (
            "prediction_id|"
            "trace_id|"
            "execution_identity|"
            "decision_trace_id"
        ),
        "--",
        "backend_v2/layer10_outcomes/outcome_runtime.py",
    ],


    # ========================================================================
    # 9. Learning dataset identity propagation
    # ========================================================================

    [
        "git",
        "grep",
        "-n",
        "-C",
        "35",
        "-E",
        (
            "prediction_id|"
            "trace_id|"
            "execution_identity|"
            "decision_trace_id"
        ),
        "--",
        "backend_v2",
    ],


    # ========================================================================
    # 10. Duplicate protection
    # ========================================================================

    [
        "git",
        "grep",
        "-n",
        "-C",
        "30",
        "-E",
        (
            "_built_prediction_ids|"
            "already.*built|"
            "duplicate|"
            "idempot|"
            "learning_status"
        ),
        "--",
        "backend_v2/layer10_outcomes",
    ],


    # ========================================================================
    # 11. LEARNED transition
    # ========================================================================

    [
        "git",
        "grep",
        "-n",
        "-C",
        "30",
        "-E",
        (
            "transition_state|"
            "\"LEARNED\"|"
            "'LEARNED'|"
            "learning_status"
        ),
        "--",
        "backend_v2",
    ],


    # ========================================================================
    # 12. Dangerous reconstruction patterns
    #
    # Dataset lineage must come from authoritative persisted Prediction /
    # Outcome data, not from arbitrary event payload reconstruction.
    # ========================================================================

    [
        "git",
        "grep",
        "-n",
        "-C",
        "15",
        "-E",
        (
            "DecisionTrace.*build|"
            "build.*DecisionTrace|"
            "candidate_id.*prediction|"
            "opportunity_id.*prediction|"
            "signal.*prediction|"
            "market_state.*prediction"
        ),
        "--",
        "backend_v2/layer10_outcomes",
    ],


    # ========================================================================
    # 13. Forbidden lineage inference
    # ========================================================================

    [
        "git",
        "grep",
        "-n",
        "-C",
        "15",
        "-E",
        (
            "trace_id.*prediction_id|"
            "prediction_id.*trace_id|"
            "execution_identity.*prediction_id|"
            "prediction_id.*execution_identity|"
            "candidate_id.*trace_id|"
            "opportunity_id.*trace_id"
        ),
        "--",
        "backend_v2/layer10_outcomes",
    ],


    # ========================================================================
    # 14. DecisionTrace resolution
    # ========================================================================

    [
        "git",
        "grep",
        "-n",
        "-C",
        "35",
        "-E",
        (
            "resolve\\(|"
            "decision_trace_id|"
            "decision_reference|"
            "DecisionTrace"
        ),
        "--",
        "backend_v2",
    ],


    # ========================================================================
    # 15. Existing B4 assertions
    # ========================================================================

    [
        "git",
        "grep",
        "-n",
        "-C",
        "20",
        "-E",
        (
            "assert.*trace_id|"
            "assert.*execution_identity|"
            "assert.*prediction_id|"
            "assert.*decision_trace_id|"
            "assert.*LEARNED|"
            "assert.*len\\("
        ),
        "--",
        "backend_v2/tests/test_phase2c_b4_learning_dataset_runtime.py",
    ],


    # ========================================================================
    # 16. Full B4 test file
    # ========================================================================

    [
        "git",
        "grep",
        "-n",
        "-E",
        ".*",
        "--",
        "backend_v2/tests/test_phase2c_b4_learning_dataset_runtime.py",
    ],


    # ========================================================================
    # 17. Learning dataset records/contracts
    # ========================================================================

    [
        "git",
        "grep",
        "-n",
        "-C",
        "25",
        "-E",
        (
            "LearningDatasetRecord|"
            "DatasetRecord|"
            "prediction_id|"
            "execution_identity|"
            "decision_trace_id"
        ),
        "--",
        "backend_v2",
    ],


    # ========================================================================
    # 18. Event publication / subscription
    # ========================================================================

    [
        "git",
        "grep",
        "-n",
        "-C",
        "25",
        "-E",
        (
            "PREDICTION_EVALUATED_EVENT|"
            "subscribe\\(|"
            "publish\\("
        ),
        "--",
        "backend_v2",
    ],


    # ========================================================================
    # 19. Persistence failure handling
    # ========================================================================

    [
        "git",
        "grep",
        "-n",
        "-C",
        "30",
        "-E",
        (
            "except Exception|"
            "save_dataset_row|"
            "LearningDatasetBuilder.build failed|"
            "transition_state"
        ),
        "--",
        "backend_v2/layer10_outcomes",
    ],


    # ========================================================================
    # 20. B5 architecture decision references
    #
    # B5 documentation already describes the intended DecisionTrace ->
    # learning-dataset lineage.
    # ========================================================================

    [
        "git",
        "grep",
        "-n",
        "-C",
        "25",
        "-E",
        (
            "B4|"
            "LearningDatasetBuilder|"
            "LearningDatasetRecord|"
            "decision_trace_id|"
            "resolve\\("
        ),
        "--",
        "PHASE2C_B5_ARCHITECTURE_DECISION.md",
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
    print("B4 LEARNING DATASET RUNTIME FORENSIC AUDIT")
    print("=" * 100)

    print(f"Repository : {REPO_ROOT}")
    print(f"Output     : {OUTPUT_FILE}")
    print(f"Commands   : {len(COMMANDS)}")
    print()

    sections: list[str] = []

    sections.append(
        "\n".join(
            [
                "B4 LEARNING DATASET RUNTIME FORENSIC AUDIT",
                f"Repository: {REPO_ROOT}",
                "=" * 100,
                "",
                "Required runtime path:",
                "",
                "PREDICTION_EVALUATED_EVENT",
                "        ↓",
                "OutcomeRuntime._handle_event",
                "        ↓",
                "_build_and_persist_dataset_row",
                "        ↓",
                "PredictionLifecycleManager.get_prediction(prediction_id)",
                "        ↓",
                "LearningDatasetBuilder.build()",
                "        ↓",
                "DatasetRepository.save_dataset_row()",
                "",
                "Identity invariants:",
                "",
                "trace_id             = lifecycle identity",
                "execution_identity   = execution-attempt identity",
                "prediction_id        = prediction lifecycle identity",
                "decision_trace_id    = DecisionTrace artifact identity",
                "",
                "These identities must remain DISTINCT.",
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
    print("B4 LEARNING DATASET RUNTIME FORENSIC AUDIT COMPLETE")
    print("=" * 100)

    print(f"Output created : {OUTPUT_FILE}")
    print(f"Commands run   : {len(COMMANDS)}")
    print("Source modified: NO")
    print("Tests executed : NO")
    print("Database changed: NO")
    print("Commit created : NO")
    print("Push performed : NO")


if __name__ == "__main__":
    main()