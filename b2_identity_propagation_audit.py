from __future__ import annotations

import ast
from pathlib import Path
from datetime import datetime


REPO_ROOT = Path(__file__).resolve().parent

OUTPUT_DIR = REPO_ROOT / "b2_identity_propagation_audit"
OUTPUT_FILE = OUTPUT_DIR / "b2_identity_propagation_audit_output.txt"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


TARGET_DIRS = [
    REPO_ROOT / "backend_v2" / "core",
    REPO_ROOT / "backend_v2" / "layer7_signals",
    REPO_ROOT / "backend_v2" / "layer8_risk",
    REPO_ROOT / "backend_v2" / "layer9_execution",
    REPO_ROOT / "backend_v2" / "layer10_outcomes",
    REPO_ROOT / "backend_v2" / "layer19_capital",
    REPO_ROOT / "backend_v2" / "tests",
]


IDENTITIES = [
    "trace_id",
    "decision_trace_id",
    "decision_artifact_id",
    "lifecycle_trace_id",
    "execution_identity",
]


EVENTS = [
    "SIGNAL_GENERATED_EVENT",
    "RISK_ENGINE_INVOKED",
    "RISK_APPROVED_EVENT",
    "RISK_BLOCKED_EVENT",
    "EXECUTION_CREATED_EVENT",
    "POSITION_OPENED_EVENT",
    "PREDICTION_EVALUATED_EVENT",
]


def rel(path: Path) -> str:
    try:
        return str(path.relative_to(REPO_ROOT))
    except ValueError:
        return str(path)


def read(path: Path) -> list[str]:
    try:
        return path.read_text(
            encoding="utf-8",
            errors="replace",
        ).splitlines()
    except Exception:
        return []


def files():
    seen = set()

    for root in TARGET_DIRS:

        if not root.exists():
            continue

        for path in root.rglob("*.py"):

            if path in seen:
                continue

            seen.add(path)
            yield path


def section(title: str) -> str:
    return (
        "\n"
        + "=" * 110
        + "\n"
        + title
        + "\n"
        + "=" * 110
        + "\n"
    )


def hits(lines, terms):
    result = []

    for number, line in enumerate(lines, 1):

        for term in terms:

            if term in line:
                result.append(
                    (
                        number,
                        term,
                        line.strip(),
                    )
                )

    return result


def ast_ok(path: Path) -> bool:
    try:
        ast.parse(
            path.read_text(
                encoding="utf-8",
                errors="replace",
            )
        )
        return True
    except Exception:
        return False


def main():

    all_files = list(files())

    output = []

    output.append(
        "B2 END-TO-END IDENTITY PROPAGATION AUDIT"
    )

    output.append("=" * 110)

    output.append(
        f"Repository : {REPO_ROOT}"
    )

    output.append(
        f"Timestamp  : {datetime.now().isoformat()}"
    )

    output.append(
        "MODE       : READ-ONLY"
    )

    output.append(
        "RUNTIME    : NOT STARTED"
    )

    output.append(
        "BROKER     : NOT CONTACTED"
    )

    output.append(
        "WEBSOCKET  : NOT STARTED"
    )

    output.append(
        "MARKET DATA: NOT REQUESTED"
    )

    # ==============================================================
    # 1. REPOSITORY
    # ==============================================================

    output.append(
        section("1. REPOSITORY STATIC HEALTH")
    )

    output.append(
        f"Python files discovered: {len(all_files)}"
    )

    syntax_failures = []

    for path in all_files:

        if not ast_ok(path):
            syntax_failures.append(path)

    if syntax_failures:

        output.append(
            "[FAIL] Python syntax failures:"
        )

        for path in syntax_failures:
            output.append(
                f"    {rel(path)}"
            )

    else:

        output.append(
            "[PASS] All discovered Python files parse successfully."
        )

    # ==============================================================
    # 2. CANONICAL IDENTITY DEFINITIONS
    # ==============================================================

    output.append(
        section("2. CANONICAL IDENTITY DEFINITIONS")
    )

    identity_files = []

    for path in all_files:

        text = "\n".join(read(path))

        if (
            "class DecisionTrace" in text
            or "class Signal" in text
            or "class Execution" in text
            or "execution_identity" in text
        ):

            identity_files.append(path)

    for path in identity_files:

        lines = read(path)

        matched = hits(
            lines,
            [
                "class DecisionTrace",
                "class Signal",
                "class Execution",
                "trace_id:",
                "decision_trace_id:",
                "execution_identity:",
                "lifecycle_trace_id:",
            ],
        )

        if not matched:
            continue

        output.append(
            f"\nFILE: {rel(path)}"
        )

        for number, term, text in matched:

            output.append(
                f"L{number} [{term}] {text}"
            )

    # ==============================================================
    # 3. LAYER 7
    # ==============================================================

    output.append(
        section("3. LAYER 7 → SIGNAL_GENERATED_EVENT")
    )

    layer7 = [
        path
        for path in all_files
        if "layer7_signals" in str(path)
    ]

    for path in layer7:

        lines = read(path)

        matched = hits(
            lines,
            [
                "trace_id",
                "decision_trace_id",
                "decision_artifact_id",
                "SIGNAL_GENERATED_EVENT",
                "DecisionTrace",
            ],
        )

        if not matched:
            continue

        output.append(
            f"\nFILE: {rel(path)}"
        )

        for number, term, text in matched:

            output.append(
                f"L{number} [{term}] {text}"
            )

    # ==============================================================
    # 4. LAYER 8
    # ==============================================================

    output.append(
        section("4. LAYER 8 RISK PROPAGATION")
    )

    layer8 = [
        path
        for path in all_files
        if "layer8_risk" in str(path)
    ]

    for path in layer8:

        lines = read(path)

        matched = hits(
            lines,
            [
                "trace_id",
                "decision_trace_id",
                "SIGNAL_GENERATED_EVENT",
                "RISK_APPROVED_EVENT",
                "RISK_BLOCKED_EVENT",
                "_extract_trace_id",
            ],
        )

        if not matched:
            continue

        output.append(
            f"\nFILE: {rel(path)}"
        )

        for number, term, text in matched:

            output.append(
                f"L{number} [{term}] {text}"
            )

    # ==============================================================
    # 5. LAYER 9
    # ==============================================================

    output.append(
        section("5. LAYER 9 EXECUTION PROPAGATION")
    )

    layer9 = [
        path
        for path in all_files
        if "layer9_execution" in str(path)
    ]

    for path in layer9:

        lines = read(path)

        matched = hits(
            lines,
            [
                "trace_id",
                "decision_trace_id",
                "execution_identity",
                "EXECUTION_CREATED_EVENT",
                "POSITION_OPENED_EVENT",
            ],
        )

        if not matched:
            continue

        output.append(
            f"\nFILE: {rel(path)}"
        )

        for number, term, text in matched:

            output.append(
                f"L{number} [{term}] {text}"
            )

    # ==============================================================
    # 6. LAYER 10
    # ==============================================================

    output.append(
        section("6. LAYER 10 OUTCOME PROPAGATION")
    )

    layer10 = [
        path
        for path in all_files
        if "layer10_outcomes" in str(path)
    ]

    for path in layer10:

        lines = read(path)

        matched = hits(
            lines,
            [
                "trace_id",
                "decision_trace_id",
                "execution_identity",
                "PREDICTION_EVALUATED_EVENT",
                "DecisionTrace",
                "lifecycle_trace_id",
            ],
        )

        if not matched:
            continue

        output.append(
            f"\nFILE: {rel(path)}"
        )

        for number, term, text in matched:

            output.append(
                f"L{number} [{term}] {text}"
            )

    # ==============================================================
    # 7. PROPAGATION ASSIGNMENT ANALYSIS
    # ==============================================================

    output.append(
        section("7. IDENTITY ASSIGNMENT / FORWARDING PATTERNS")
    )

    propagation_patterns = [
        '"trace_id": trace_id',
        '"trace_id": payload.get("trace_id")',
        '"trace_id": execution.trace_id',
        '"decision_trace_id": decision_trace_id',
        '"decision_trace_id": payload.get("decision_trace_id")',
        '"execution_identity": execution_identity',
        'trace_id = payload.get("trace_id")',
        'decision_trace_id = payload.get("decision_trace_id")',
    ]

    found_patterns = 0

    for path in all_files:

        lines = read(path)

        for number, line in enumerate(lines, 1):

            for pattern in propagation_patterns:

                if pattern in line:

                    found_patterns += 1

                    output.append(
                        f"{rel(path)}:"
                        f"{number} [PROPAGATION] "
                        f"{line.strip()}"
                    )

    output.append(
        f"\nPropagation assignments found: {found_patterns}"
    )

    # ==============================================================
    # 8. IDENTITY COLLISION CHECK
    # ==============================================================

    output.append(
        section("8. IDENTITY COLLISION / OVERWRITE CHECK")
    )

    suspicious_patterns = [
        "trace_id = decision_trace_id",
        "decision_trace_id = trace_id",
        '"trace_id": decision_trace_id',
        '"decision_trace_id": trace_id',
        "trace_id=decision_trace_id",
        "decision_trace_id=trace_id",
    ]

    collisions = []

    for path in all_files:

        lines = read(path)

        for number, line in enumerate(lines, 1):

            for pattern in suspicious_patterns:

                if pattern in line:

                    collisions.append(
                        (
                            path,
                            number,
                            line.strip(),
                        )
                    )

    if collisions:

        output.append(
            "[WARNING] Potential identity collision/alias:"
        )

        for path, number, line in collisions:

            output.append(
                f"{rel(path)}:{number} {line}"
            )

    else:

        output.append(
            "[PASS] No direct trace_id ↔ decision_trace_id "
            "assignment collision detected."
        )

    # ==============================================================
    # 9. DECISIONTRACE SEPARATION
    # ==============================================================

    output.append(
        section("9. DECISIONTRACE IDENTITY SEPARATION")
    )

    separation_patterns = [
        "decision_trace.trace_id",
        "decision_trace.lifecycle_trace_id",
        "decision_trace_id = decision_trace.trace_id",
        "decision_artifact_id = decision_trace.trace_id",
        "trace_id != lifecycle_id",
        "lifecycle_trace_id != execution_identity",
    ]

    separation_count = 0

    for path in all_files:

        lines = read(path)

        for number, line in enumerate(lines, 1):

            for pattern in separation_patterns:

                if pattern in line:

                    separation_count += 1

                    output.append(
                        f"{rel(path)}:"
                        f"{number} [SEPARATION] "
                        f"{line.strip()}"
                    )

    output.append(
        f"\nIdentity-separation evidence count: {separation_count}"
    )

    # ==============================================================
    # 10. TEST CONTRACTS
    # ==============================================================

    output.append(
        section("10. EXISTING TEST CONTRACTS")
    )

    tests = [
        path
        for path in all_files
        if "tests" in str(path)
    ]

    relevant_tests = []

    for path in tests:

        text = "\n".join(read(path))

        if (
            "decision_trace_id" in text
            or "execution_identity" in text
        ):

            relevant_tests.append(path)

    for path in relevant_tests:

        lines = read(path)

        matched = hits(
            lines,
            [
                "assert",
                "decision_trace_id",
                "execution_identity",
                "lifecycle_trace_id",
            ],
        )

        if not matched:
            continue

        output.append(
            f"\nTEST: {rel(path)}"
        )

        for number, term, text in matched:

            if (
                "decision_trace_id" in text
                or "execution_identity" in text
                or "lifecycle_trace_id" in text
            ):

                output.append(
                    f"L{number} [{term}] {text}"
                )

    # ==============================================================
    # 11. CONTRACT MATRIX
    # ==============================================================

    output.append(
        section("11. EXPECTED IDENTITY CONTRACT")
    )

    output.append(
        "LIFECYCLE IDENTITY"
    )

    output.append(
        "    trace_id"
    )

    output.append(
        "    Source: trace_id_service"
    )

    output.append(
        "    Purpose: end-to-end lifecycle correlation"
    )

    output.append("")
    output.append(
        "DECISION ARTIFACT IDENTITY"
    )

    output.append(
        "    DecisionTrace.trace_id"
    )

    output.append(
        "    Published as: decision_artifact_id / decision_trace_id"
    )

    output.append(
        "    Purpose: resolve canonical DecisionTrace"
    )

    output.append("")
    output.append(
        "EXECUTION IDENTITY"
    )

    output.append(
        "    execution_identity"
    )

    output.append(
        "    Purpose: distinguish execution attempts"
    )

    # ==============================================================
    # 12. RELEASE GATE
    # ==============================================================

    output.append(
        section("12. B2 RELEASE-GATE")
    )

    if collisions:

        output.append(
            "STATUS: FAIL"
        )

        output.append(
            "Reason:"
        )

        output.append(
            "Potential trace identity collision detected."
        )

        output.append(
            "Do NOT modify automatically."
        )

    elif separation_count == 0:

        output.append(
            "STATUS: INCONCLUSIVE"
        )

        output.append(
            "No sufficient identity-separation evidence detected."
        )

    else:

        output.append(
            "STATUS: STATIC PROPAGATION CONTRACT PRESENT"
        )

        output.append(
            "trace_id, decision_trace_id and execution_identity "
            "appear to have distinct responsibilities."
        )

        output.append(
            "Next step: verify actual runtime event propagation "
            "using isolated tests only."
        )

    output.append("")

    output.append(
        "SAFETY GATE:"
    )

    output.append(
        "    NO application launch"
    )

    output.append(
        "    NO websocket"
    )

    output.append(
        "    NO broker"
    )

    output.append(
        "    NO market-data request"
    )

    output.append(
        "    NO live order"
    )

    output.append("")

    output.append(
        "NO FILES WERE MODIFIED."
    )

    OUTPUT_FILE.write_text(
        "\n".join(output),
        encoding="utf-8",
    )

    print("\n".join(output))

    print(
        "\n[DONE] Output:"
    )

    print(
        OUTPUT_FILE
    )


if __name__ == "__main__":
    main()