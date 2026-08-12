from __future__ import annotations

import ast
from pathlib import Path
from datetime import datetime


REPO_ROOT = Path(__file__).resolve().parent

OUTPUT_DIR = REPO_ROOT / "b1_canonical_identity_bridge_audit"
OUTPUT_FILE = OUTPUT_DIR / "b1_canonical_identity_bridge_audit_output.txt"


TARGET_PATHS = [
    REPO_ROOT / "backend_v2" / "core",
    REPO_ROOT / "backend_v2" / "layer7_signals",
    REPO_ROOT / "backend_v2" / "layer8_risk",
    REPO_ROOT / "backend_v2" / "layer9_execution",
    REPO_ROOT / "backend_v2" / "layer10_outcomes",
    REPO_ROOT / "backend_v2" / "tests",
]


IDENTITY_TERMS = [
    "trace_id",
    "decision_trace_id",
    "decision_artifact_id",
    "lifecycle_trace_id",
    "DecisionTrace",
]


EVENT_TERMS = [
    "SIGNAL_GENERATED_EVENT",
    "RISK_ENGINE_INVOKED",
    "RISK_APPROVED_EVENT",
    "RISK_BLOCKED_EVENT",
    "EXECUTION_CREATED_EVENT",
    "POSITION_OPENED_EVENT",
    "PREDICTION_EVALUATED_EVENT",
]


def banner(title: str) -> str:
    return (
        "\n"
        + "=" * 110
        + "\n"
        + title
        + "\n"
        + "=" * 110
        + "\n"
    )


def get_python_files():
    seen = set()

    for root in TARGET_PATHS:
        if not root.exists():
            continue

        for path in root.rglob("*.py"):
            if path in seen:
                continue

            seen.add(path)
            yield path


def read_lines(path: Path):
    try:
        return path.read_text(
            encoding="utf-8",
            errors="replace",
        ).splitlines()
    except Exception:
        return []


def find_terms(lines, terms):
    results = []

    for line_number, line in enumerate(lines, start=1):

        for term in terms:

            if term in line:
                results.append(
                    (
                        line_number,
                        term,
                        line.strip(),
                    )
                )

    return results


def relative(path: Path) -> str:
    try:
        return str(path.relative_to(REPO_ROOT))
    except ValueError:
        return str(path)


def ast_parse(path: Path):
    try:
        return ast.parse(
            path.read_text(
                encoding="utf-8",
                errors="replace",
            )
        )
    except Exception:
        return None


def main():

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    output = []

    output.append(
        "B1 CANONICAL IDENTITY BRIDGE AUDIT"
    )

    output.append(
        "=" * 110
    )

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

    # ================================================================
    # FILE DISCOVERY
    # ================================================================

    files = list(get_python_files())

    output.append(
        banner("1. TARGET FILE DISCOVERY")
    )

    output.append(
        f"Python files inspected: {len(files)}"
    )

    # ================================================================
    # DECISIONTRACE DISCOVERY
    # ================================================================

    output.append(
        banner("2. DECISIONTRACE DEFINITIONS")
    )

    decisiontrace_files = []

    for path in files:

        lines = read_lines(path)

        if "DecisionTrace" in "\n".join(lines):
            decisiontrace_files.append(path)

    if not decisiontrace_files:

        output.append(
            "[WARNING] No DecisionTrace reference found."
        )

    else:

        for path in decisiontrace_files:

            output.append(
                f"\nFILE: {relative(path)}"
            )

            lines = read_lines(path)

            for number, term, text in find_terms(
                lines,
                ["DecisionTrace", "trace_id"],
            ):

                output.append(
                    f"L{number} [{term}] {text}"
                )

    # ================================================================
    # SIGNAL DATACLASS / MODEL
    # ================================================================

    output.append(
        banner("3. SIGNAL IDENTITY MODEL")
    )

    signal_files = [
        path
        for path in files
        if (
            "signal" in path.name.lower()
            or "Signal" in path.name
        )
    ]

    for path in signal_files:

        lines = read_lines(path)
        text = "\n".join(lines)

        if "trace_id" not in text:
            continue

        output.append(
            f"\nFILE: {relative(path)}"
        )

        for number, term, text_line in find_terms(
            lines,
            [
                "trace_id",
                "decision_trace_id",
                "DecisionTrace",
            ],
        ):

            output.append(
                f"L{number} [{term}] {text_line}"
            )

    # ================================================================
    # LAYER 7 IDENTITY PRODUCTION
    # ================================================================

    output.append(
        banner("4. LAYER 7 IDENTITY PRODUCTION")
    )

    layer7_files = [
        path
        for path in files
        if "layer7_signals" in str(path)
    ]

    for path in layer7_files:

        lines = read_lines(path)

        hits = find_terms(
            lines,
            [
                "trace_id",
                "decision_trace_id",
                "decision_artifact_id",
                "DecisionTrace",
                "SIGNAL_GENERATED_EVENT",
            ],
        )

        if not hits:
            continue

        output.append(
            f"\nFILE: {relative(path)}"
        )

        for number, term, text in hits:

            output.append(
                f"L{number} [{term}] {text}"
            )

    # ================================================================
    # LAYER 8 INPUT EXTRACTION
    # ================================================================

    output.append(
        banner("5. LAYER 8 INPUT IDENTITY EXTRACTION")
    )

    layer8_files = [
        path
        for path in files
        if "layer8_risk" in str(path)
    ]

    for path in layer8_files:

        lines = read_lines(path)

        hits = find_terms(
            lines,
            [
                "trace_id",
                "decision_trace_id",
                "decision_artifact_id",
                "decision_trace",
                "SIGNAL_GENERATED_EVENT",
            ],
        )

        if not hits:
            continue

        output.append(
            f"\nFILE: {relative(path)}"
        )

        for number, term, text in hits:

            output.append(
                f"L{number} [{term}] {text}"
            )

    # ================================================================
    # EXPLICIT BRIDGE DETECTION
    # ================================================================

    output.append(
        banner("6. TRACE_ID ↔ DECISION_TRACE_ID BRIDGE DETECTION")
    )

    bridge_patterns = [
        "trace_id = payload.get(\"decision_trace_id\")",
        "trace_id = payload.get(\"decision_trace\")",
        "trace_id = payload.get(\"trace_id\")",
        "decision_trace_id = payload.get(\"trace_id\")",
        "\"trace_id\": decision_trace_id",
        "\"decision_trace_id\": trace_id",
        "trace_id=decision_trace_id",
        "decision_trace_id=trace_id",
    ]

    bridge_found = False

    for path in files:

        lines = read_lines(path)

        for number, line in enumerate(
            lines,
            start=1,
        ):

            for pattern in bridge_patterns:

                if pattern in line:

                    bridge_found = True

                    output.append(
                        f"{relative(path)}:"
                        f"{number} [BRIDGE] {line.strip()}"
                    )

    if not bridge_found:

        output.append(
            "[WARNING] No explicit trace_id ↔ decision_trace_id "
            "bridge assignment detected."
        )

    # ================================================================
    # LAYER 8 FALLBACK ALIASES
    # ================================================================

    output.append(
        banner("7. LAYER 8 ALIAS / FALLBACK ANALYSIS")
    )

    for path in layer8_files:

        lines = read_lines(path)

        for number, line in enumerate(
            lines,
            start=1,
        ):

            if (
                "payload.get(\"trace_id\")" in line
                or "payload.get(\"decision_trace\")" in line
                or "getattr(payload, \"trace_id\"" in line
                or "getattr(payload, \"decision_trace\"" in line
            ):

                output.append(
                    f"{relative(path)}:"
                    f"{number} {line.strip()}"
                )

    # ================================================================
    # LAYER 9 DECISION TRACE PRESERVATION
    # ================================================================

    output.append(
        banner("8. LAYER 9 DECISION TRACE PRESERVATION")
    )

    layer9_files = [
        path
        for path in files
        if "layer9_execution" in str(path)
    ]

    for path in layer9_files:

        lines = read_lines(path)

        hits = find_terms(
            lines,
            [
                "decision_trace_id",
                "trace_id",
                "execution_identity",
                "EXECUTION_CREATED_EVENT",
                "POSITION_OPENED_EVENT",
            ],
        )

        if not hits:
            continue

        output.append(
            f"\nFILE: {relative(path)}"
        )

        for number, term, text in hits:

            output.append(
                f"L{number} [{term}] {text}"
            )

    # ================================================================
    # LAYER 10 / B5 CONTRACT
    # ================================================================

    output.append(
        banner("9. LAYER 10 / B5 DECISION TRACE CONSUMPTION")
    )

    layer10_files = [
        path
        for path in files
        if "layer10_outcomes" in str(path)
    ]

    for path in layer10_files:

        lines = read_lines(path)

        hits = find_terms(
            lines,
            [
                "decision_trace_id",
                "trace_id",
                "lifecycle_trace_id",
                "resolver(decision_trace_id)",
                "DecisionTrace",
            ],
        )

        if not hits:
            continue

        output.append(
            f"\nFILE: {relative(path)}"
        )

        for number, term, text in hits:

            output.append(
                f"L{number} [{term}] {text}"
            )

    # ================================================================
    # TEST CONTRACTS
    # ================================================================

    output.append(
        banner("10. TEST CONTRACT IDENTITY EXPECTATIONS")
    )

    test_files = [
        path
        for path in files
        if "tests" in str(path)
    ]

    for path in test_files:

        lines = read_lines(path)

        hits = find_terms(
            lines,
            [
                "decision_trace_id",
                "trace_id",
                "DecisionTrace",
                "SIGNAL_GENERATED_EVENT",
            ],
        )

        if not hits:
            continue

        output.append(
            f"\nTEST: {relative(path)}"
        )

        for number, term, text in hits:

            output.append(
                f"L{number} [{term}] {text}"
            )

    # ================================================================
    # STATIC CONTRACT MATRIX
    # ================================================================

    output.append(
        banner("11. STATIC IDENTITY CONTRACT MATRIX")
    )

    output.append(
        "Authoritative object:"
    )

    output.append(
        "    DecisionTrace"
    )

    output.append(
        ""
    )

    output.append(
        "Candidate identity fields:"
    )

    output.append(
        "    trace_id"
    )

    output.append(
        "    decision_trace_id"
    )

    output.append(
        "    decision_artifact_id"
    )

    output.append(
        "    lifecycle_trace_id"
    )

    output.append(
        ""
    )

    output.append(
        "The audit will NOT assume these fields are equivalent."
    )

    output.append(
        "Equivalence must be explicitly demonstrated by source code "
        "or an explicit contract."
    )

    # ================================================================
    # FINAL DECISION
    # ================================================================

    output.append(
        banner("12. B1 RELEASE-GATE DECISION")
    )

    output.append(
        "CURRENT STATE:"
    )

    output.append(
        "    STATIC IDENTITY CONTRACT REQUIRES RECONCILIATION"
    )

    output.append(
        ""
    )

    output.append(
        "KNOWN OBSERVATION:"
    )

    output.append(
        "    Layer 8 requires trace_id."
    )

    output.append(
        "    Layer 7 currently exposes decision_trace_id as the "
        "explicit DecisionTrace carrier."
    )

    output.append(
        ""
    )

    output.append(
        "NEXT REQUIRED PROOF:"
    )

    output.append(
        "    Prove whether Layer 7's trace_id and "
        "decision_trace_id are intentionally identical."
    )

    output.append(
        "    If they are identical, prove where that equality is "
        "established."
    )

    output.append(
        "    If they are different, prove which one is the "
        "authoritative lifecycle identity."
    )

    output.append(
        ""
    )

    output.append(
        "SAFETY:"
    )

    output.append(
        "    DO NOT launch application."
    )

    output.append(
        "    DO NOT start WebSocket."
    )

    output.append(
        "    DO NOT contact broker."
    )

    output.append(
        "    DO NOT perform live trading validation."
    )

    output.append(
        ""
    )

    output.append(
        "NO FILES WERE MODIFIED."
    )

    OUTPUT_FILE.write_text(
        "\n".join(output),
        encoding="utf-8",
    )

    print("\n".join(output))

    print(
        "\n[DONE] Output saved to:"
    )

    print(
        OUTPUT_FILE
    )


if __name__ == "__main__":
    main()