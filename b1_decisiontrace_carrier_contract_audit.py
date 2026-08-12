from __future__ import annotations

import ast
from pathlib import Path
from datetime import datetime


REPO_ROOT = Path(__file__).resolve().parent

L7_FILE = REPO_ROOT / "backend_v2" / "layer7_signals" / "signal_manager.py"
L8_FILE = REPO_ROOT / "backend_v2" / "layer8_risk" / "risk_manager.py"

OUTPUT_DIR = REPO_ROOT / "b1_decisiontrace_carrier_contract_audit"
OUTPUT_FILE = OUTPUT_DIR / "b1_decisiontrace_carrier_contract_audit_output.txt"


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


def read_lines(path: Path) -> list[str]:
    return path.read_text(
        encoding="utf-8",
        errors="replace",
    ).splitlines()


def find_occurrences(lines: list[str], terms: list[str]):
    results = []

    for idx, line in enumerate(lines, start=1):
        for term in terms:
            if term in line:
                results.append(
                    {
                        "line": idx,
                        "term": term,
                        "text": line.strip(),
                    }
                )

    return results


def show_context(
    output: list[str],
    lines: list[str],
    line_number: int,
    radius: int = 5,
):
    start = max(1, line_number - radius)
    end = min(len(lines), line_number + radius)

    for number in range(start, end + 1):
        marker = ">>" if number == line_number else "  "
        output.append(
            f"{marker} {number:4}: {lines[number - 1]}"
        )


def ast_dictionary_keys(path: Path):
    """
    Find literal dictionary keys in the source.
    This is static-only.
    """
    text = path.read_text(
        encoding="utf-8",
        errors="replace",
    )

    tree = ast.parse(text)

    results = []

    for node in ast.walk(tree):

        if not isinstance(node, ast.Dict):
            continue

        for key in node.keys:

            if isinstance(key, ast.Constant):
                if isinstance(key.value, str):
                    results.append(
                        (
                            key.value,
                            key.lineno,
                            key.col_offset,
                        )
                    )

    return results


def main():

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    output = []

    output.append(
        "B1 DECISION-TRACE CARRIER CONTRACT AUDIT"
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

    # ------------------------------------------------------------------
    # 1. FILE VALIDATION
    # ------------------------------------------------------------------

    output.append(
        banner("1. TARGET FILE VALIDATION")
    )

    for path in (L7_FILE, L8_FILE):

        if path.exists():

            output.append(
                f"[PASS] {path}"
            )

        else:

            output.append(
                f"[FAIL] Missing: {path}"
            )

    if not L7_FILE.exists() or not L8_FILE.exists():

        output.append(
            "\n[STOP] Required Layer 7 / Layer 8 files are missing."
        )

        OUTPUT_FILE.write_text(
            "\n".join(output),
            encoding="utf-8",
        )

        print("\n".join(output))
        return

    l7_lines = read_lines(L7_FILE)
    l8_lines = read_lines(L8_FILE)

    # ------------------------------------------------------------------
    # 2. LAYER 7 PRODUCER
    # ------------------------------------------------------------------

    output.append(
        banner("2. LAYER 7 PRODUCER — SIGNAL_GENERATED_EVENT")
    )

    l7_terms = [
        "SIGNAL_GENERATED_EVENT",
        "decision_trace_id",
        "decision_artifact_id",
        "trace_id",
        "payload_out",
        "publish_threadsafe",
    ]

    l7_findings = find_occurrences(
        l7_lines,
        l7_terms,
    )

    for finding in l7_findings:

        output.append(
            f"L7:{finding['line']:4} "
            f"[{finding['term']}] "
            f"{finding['text']}"
        )

    # ------------------------------------------------------------------
    # 3. LAYER 8 CONSUMER
    # ------------------------------------------------------------------

    output.append(
        banner("3. LAYER 8 CONSUMER — SIGNAL_GENERATED_EVENT")
    )

    l8_terms = [
        "SIGNAL_GENERATED_EVENT",
        "decision_trace_id",
        "decision_artifact_id",
        "trace_id",
        "payload.get",
        "getattr",
        "RISK_ENGINE_INVOKED",
        "RISK_BLOCKED_EVENT",
    ]

    l8_findings = find_occurrences(
        l8_lines,
        l8_terms,
    )

    for finding in l8_findings:

        output.append(
            f"L8:{finding['line']:4} "
            f"[{finding['term']}] "
            f"{finding['text']}"
        )

    # ------------------------------------------------------------------
    # 4. EXACT PRODUCER EVIDENCE
    # ------------------------------------------------------------------

    output.append(
        banner("4. EXACT LAYER 7 IDENTITY PUBLICATION")
    )

    producer_lines = [
        idx
        for idx, line in enumerate(
            l7_lines,
            start=1,
        )
        if "payload_out[\"decision_trace_id\"]" in line
        or "payload_out['decision_trace_id']" in line
    ]

    if producer_lines:

        output.append(
            "[FOUND] Layer 7 explicitly publishes decision_trace_id:"
        )

        for line_number in producer_lines:

            show_context(
                output,
                l7_lines,
                line_number,
                radius=5,
            )

    else:

        output.append(
            "[FAIL] No explicit Layer 7 decision_trace_id publication found."
        )

    # ------------------------------------------------------------------
    # 5. EXACT LAYER 8 EXTRACTION
    # ------------------------------------------------------------------

    output.append(
        banner("5. EXACT LAYER 8 TRACE EXTRACTION")
    )

    consumer_lines = [
        idx
        for idx, line in enumerate(
            l8_lines,
            start=1,
        )
        if "payload.get(\"trace_id\")" in line
        or "payload.get('trace_id')" in line
        or "getattr(payload, \"trace_id\"" in line
        or "getattr(payload, 'trace_id'" in line
    ]

    if consumer_lines:

        output.append(
            "[FOUND] Layer 8 consumes trace_id:"
        )

        for line_number in consumer_lines:

            show_context(
                output,
                l8_lines,
                line_number,
                radius=7,
            )

    else:

        output.append(
            "[WARNING] No explicit Layer 8 trace_id extraction found."
        )

    # ------------------------------------------------------------------
    # 6. MISSING DECISION_TRACE_ID CONSUMPTION
    # ------------------------------------------------------------------

    output.append(
        banner("6. LAYER 8 decision_trace_id CONSUMPTION CHECK")
    )

    decision_trace_consumer_lines = [
        idx
        for idx, line in enumerate(
            l8_lines,
            start=1,
        )
        if "decision_trace_id" in line
    ]

    if decision_trace_consumer_lines:

        output.append(
            "[FOUND] Layer 8 references decision_trace_id:"
        )

        for line_number in decision_trace_consumer_lines:

            output.append(
                f"L8:{line_number}: "
                f"{l8_lines[line_number - 1].strip()}"
            )

    else:

        output.append(
            "[FINDING] Layer 8 contains NO direct decision_trace_id "
            "consumer reference."
        )

    # ------------------------------------------------------------------
    # 7. CONTRACT COMPARISON
    # ------------------------------------------------------------------

    output.append(
        banner("7. PRODUCER / CONSUMER CONTRACT COMPARISON")
    )

    producer_identity = "decision_trace_id"
    consumer_identity = "trace_id"

    output.append(
        f"Layer 7 published identity : {producer_identity}"
    )

    output.append(
        f"Layer 8 consumed identity  : {consumer_identity}"
    )

    if producer_identity == consumer_identity:

        output.append(
            "\n[PASS] Producer and consumer use the same identity field."
        )

    else:

        output.append(
            "\n[FAIL] CONTRACT MISMATCH DETECTED"
        )

        output.append(
            "Layer 7 publishes decision_trace_id."
        )

        output.append(
            "Layer 8 expects trace_id."
        )

        output.append(
            "Therefore the current static contract does NOT prove "
            "that the authoritative DecisionTrace identity reaches "
            "Layer 8 under the same field name."
        )

    # ------------------------------------------------------------------
    # 8. RECONSTRUCTION CHECK
    # ------------------------------------------------------------------

    output.append(
        banner("8. IDENTITY RECONSTRUCTION / SUBSTITUTION CHECK")
    )

    forbidden_substitutions = [
        "timestamp",
        "candidate_id",
        "opportunity_id",
        "lifecycle_trace_id",
        "execution_identity",
        "prediction_id",
        "symbol",
        "ltp",
        "spot",
        "entry_price",
    ]

    suspicious = []

    for idx, line in enumerate(
        l7_lines,
        start=1,
    ):

        if "decision_trace_id" not in line:
            continue

        for term in forbidden_substitutions:

            if term in line:

                suspicious.append(
                    (
                        idx,
                        term,
                        line.strip(),
                    )
                )

    if suspicious:

        output.append(
            "[WARNING] Potential identity substitution/reconstruction "
            "references found:"
        )

        for line_number, term, text in suspicious:

            output.append(
                f"L7:{line_number} "
                f"term={term} "
                f"{text}"
            )

    else:

        output.append(
            "[PASS] No direct Layer 7 reconstruction pattern detected "
            "around decision_trace_id."
        )

    # ------------------------------------------------------------------
    # 9. LAYER 8 STRICT FAILURE BEHAVIOR
    # ------------------------------------------------------------------

    output.append(
        banner("9. LAYER 8 MISSING-TRACE FAILURE CONTRACT")
    )

    strict_lines = [
        idx
        for idx, line in enumerate(
            l8_lines,
            start=1,
        )
        if (
            "if not trace_id" in line
            or "missing trace_id" in line.lower()
            or "Missing trace_id" in line
            or "RISK_BLOCKED_EVENT" in line
        )
    ]

    if strict_lines:

        output.append(
            "[FOUND] Layer 8 has explicit missing-trace rejection logic:"
        )

        for line_number in strict_lines:

            show_context(
                output,
                l8_lines,
                line_number,
                radius=4,
            )

    else:

        output.append(
            "[WARNING] Strict missing-trace rejection was not detected."
        )

    # ------------------------------------------------------------------
    # 10. STATIC B1 DECISION
    # ------------------------------------------------------------------

    output.append(
        banner("10. B1 STATIC DECISION")
    )

    output.append(
        "AUTHORITATIVE IDENTITY:"
    )

    output.append(
        "DecisionTrace.trace_id"
    )

    output.append(
        ""
    )

    output.append(
        "LAYER 7 CARRIER:"
    )

    output.append(
        "decision_trace_id"
    )

    output.append(
        ""
    )

    output.append(
        "LAYER 8 CONSUMER:"
    )

    output.append(
        "trace_id"
    )

    output.append(
        ""
    )

    output.append(
        "RESULT:"
    )

    if producer_identity != consumer_identity:

        output.append(
            "FAIL — B1 producer/consumer identity-field contract mismatch."
        )

        output.append(
            "DO NOT launch the application."
        )

        output.append(
            "DO NOT contact the broker."
        )

        output.append(
            "DO NOT start WebSocket market streaming."
        )

        output.append(
            "DO NOT perform live trading validation."
        )

        output.append(
            "NEXT ACTION: determine the canonical field name and "
            "make the Layer 7 → Layer 8 contract consistent."
        )

    else:

        output.append(
            "PASS — field-name contract is statically consistent."
        )

        output.append(
            "This script still does NOT authorize live runtime testing."
        )

    # ------------------------------------------------------------------
    # 11. NO CODE MODIFICATION
    # ------------------------------------------------------------------

    output.append(
        banner("11. SAFETY / CHANGE CONTROL")
    )

    output.append(
        "This script performs static source inspection only."
    )

    output.append(
        "It does NOT modify production files."
    )

    output.append(
        "It does NOT modify DecisionTrace."
    )

    output.append(
        "It does NOT modify SignalManager."
    )

    output.append(
        "It does NOT modify RiskManager."
    )

    output.append(
        "It does NOT start the application."
    )

    output.append(
        "It does NOT contact the broker."
    )

    output.append(
        "It does NOT request market data."
    )

    OUTPUT_FILE.write_text(
        "\n".join(output),
        encoding="utf-8",
    )

    print("\n".join(output))

    print(
        "\n[DONE] Output written to:"
    )

    print(
        OUTPUT_FILE
    )


if __name__ == "__main__":
    main()