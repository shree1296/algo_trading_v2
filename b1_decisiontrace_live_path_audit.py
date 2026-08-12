from __future__ import annotations

import ast
import os
import re
from pathlib import Path
from datetime import datetime


REPO_ROOT = Path(__file__).resolve().parent
OUTPUT_DIR = REPO_ROOT / "b1_decisiontrace_live_path_audit"
OUTPUT_FILE = OUTPUT_DIR / "b1_decisiontrace_live_path_audit_output.txt"


EXCLUDED_DIRS = {
    ".git",
    ".venv",
    "venv",
    "__pycache__",
    "node_modules",
    "archive",
}


TARGET_FILES = [
    REPO_ROOT / "backend_v2" / "layer19_capital" / "decision_trace.py",
    REPO_ROOT / "backend_v2" / "layer7_signals" / "signal_manager.py",
    REPO_ROOT / "backend_v2" / "layer8_risk" / "risk_manager.py",
]


IDENTITY_TERMS = [
    "decision_trace_id",
    "decision_artifact_id",
    "lifecycle_trace_id",
    "trace_id",
]


def banner(text: str) -> str:
    return (
        "\n"
        + "=" * 110
        + "\n"
        + text
        + "\n"
        + "=" * 110
        + "\n"
    )


def iter_python_files(root: Path):
    for path in root.rglob("*.py"):
        if any(part in EXCLUDED_DIRS for part in path.parts):
            continue
        yield path


def read_text(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8", errors="replace")
    except Exception:
        return ""


def line_number(text: str, offset: int) -> int:
    return text.count("\n", 0, offset) + 1


def find_terms(path: Path, terms):
    text = read_text(path)
    findings = []

    if not text:
        return findings

    for term in terms:
        for match in re.finditer(re.escape(term), text):
            findings.append(
                (
                    line_number(text, match.start()),
                    term,
                    text[max(0, match.start() - 120): match.end() + 180]
                    .replace("\n", " ")
                    .strip(),
                )
            )

    return sorted(findings)


def inspect_ast(path: Path):
    text = read_text(path)
    if not text:
        return []

    try:
        tree = ast.parse(text)
    except SyntaxError as exc:
        return [f"AST_PARSE_ERROR: {exc}"]

    findings = []

    for node in ast.walk(tree):

        if isinstance(node, ast.ClassDef):
            if "DecisionTrace" in node.name:
                findings.append(
                    f"CLASS {node.name} at line {node.lineno}"
                )

        if isinstance(node, ast.Call):

            # publish / publish_sync / publish_threadsafe
            if isinstance(node.func, ast.Attribute):
                fn = node.func.attr

                if fn in {
                    "publish",
                    "publish_sync",
                    "publish_threadsafe",
                }:
                    event_name = None

                    if node.args:
                        first = node.args[0]
                        if isinstance(first, ast.Constant):
                            event_name = first.value

                    if event_name:
                        findings.append(
                            f"PUBLISH {event_name} at line {node.lineno}"
                        )

    return findings


def extract_context(path: Path, target_terms, radius=8):
    text = read_text(path)
    if not text:
        return []

    lines = text.splitlines()
    results = []

    for idx, line in enumerate(lines):

        if any(term in line for term in target_terms):

            start = max(0, idx - radius)
            end = min(len(lines), idx + radius + 1)

            results.append(
                {
                    "line": idx + 1,
                    "text": lines[idx].strip(),
                    "context": [
                        f"{n + 1}: {lines[n]}"
                        for n in range(start, end)
                    ],
                }
            )

    return results


def inspect_signal_payload(path: Path):
    text = read_text(path)

    if not text:
        return []

    lines = text.splitlines()
    findings = []

    for idx, line in enumerate(lines):

        if (
            "SIGNAL_GENERATED_EVENT" in line
            or "publish_threadsafe" in line
            or "publish_sync" in line
            or "payload_out" in line
            or "decision_trace_id" in line
            or "decision_artifact_id" in line
        ):

            start = max(0, idx - 6)
            end = min(len(lines), idx + 9)

            findings.append(
                {
                    "line": idx + 1,
                    "context": [
                        f"{n + 1}: {lines[n]}"
                        for n in range(start, end)
                    ],
                }
            )

    return findings


def inspect_risk_carrier(path: Path):
    text = read_text(path)

    if not text:
        return []

    lines = text.splitlines()
    findings = []

    for idx, line in enumerate(lines):

        if any(
            term in line
            for term in (
                "trace_id",
                "decision_trace_id",
                "SIGNAL_GENERATED_EVENT",
                "handle_signal",
            )
        ):

            start = max(0, idx - 6)
            end = min(len(lines), idx + 10)

            findings.append(
                {
                    "line": idx + 1,
                    "context": [
                        f"{n + 1}: {lines[n]}"
                        for n in range(start, end)
                    ],
                }
            )

    return findings


def main():

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    output = []

    output.append("B1 DECISION-TRACE LIVE PATH AUDIT")
    output.append("=" * 110)
    output.append(f"Repository : {REPO_ROOT}")
    output.append(f"Output     : {OUTPUT_FILE}")
    output.append("MODE       : READ-ONLY")
    output.append("MARKET     : SAFE")
    output.append("RUNTIME    : NOT STARTED")
    output.append("BROKER     : NOT CONTACTED")
    output.append("WEBSOCKET  : NOT STARTED")
    output.append("MARKET DATA: NOT REQUESTED")
    output.append(f"Timestamp  : {datetime.now().isoformat()}")

    # ------------------------------------------------------------------
    # 1. FILE DISCOVERY
    # ------------------------------------------------------------------

    output.append(banner("1. PYTHON FILE DISCOVERY"))

    files = list(iter_python_files(REPO_ROOT))

    output.append(f"Python files inspected: {len(files)}")

    # ------------------------------------------------------------------
    # 2. AUTHORITATIVE DECISIONTRACE
    # ------------------------------------------------------------------

    output.append(banner("2. AUTHORITATIVE DECISIONTRACE PRODUCER"))

    decision_trace = (
        REPO_ROOT
        / "backend_v2"
        / "layer19_capital"
        / "decision_trace.py"
    )

    if decision_trace.exists():

        output.append(f"FILE: {decision_trace}")

        findings = find_terms(
            decision_trace,
            [
                "class DecisionTrace",
                "trace_id",
                "lifecycle_trace_id",
                "decision_trace_id",
                "DecisionTrace(",
            ],
        )

        for line, term, context in findings:
            output.append(
                f"L{line} [{term}] {context}"
            )

    else:
        output.append("[FAIL] decision_trace.py not found")

    # ------------------------------------------------------------------
    # 3. LAYER 7 SIGNAL PRODUCER
    # ------------------------------------------------------------------

    output.append(banner("3. LAYER 7 SIGNAL_GENERATED_EVENT PRODUCER"))

    signal_manager = (
        REPO_ROOT
        / "backend_v2"
        / "layer7_signals"
        / "signal_manager.py"
    )

    if signal_manager.exists():

        output.append(f"FILE: {signal_manager}")

        findings = inspect_signal_payload(signal_manager)

        if findings:
            for item in findings:
                output.append(
                    f"\n--- L{item['line']} ---"
                )
                output.extend(item["context"])
        else:
            output.append(
                "[WARNING] No relevant signal payload evidence found."
            )

    else:
        output.append("[FAIL] signal_manager.py not found")

    # ------------------------------------------------------------------
    # 4. LAYER 8 CONSUMER
    # ------------------------------------------------------------------

    output.append(banner("4. LAYER 8 SIGNAL CONSUMER"))

    risk_manager = (
        REPO_ROOT
        / "backend_v2"
        / "layer8_risk"
        / "risk_manager.py"
    )

    if risk_manager.exists():

        output.append(f"FILE: {risk_manager}")

        findings = inspect_risk_carrier(risk_manager)

        if findings:
            for item in findings:
                output.append(
                    f"\n--- L{item['line']} ---"
                )
                output.extend(item["context"])
        else:
            output.append(
                "[WARNING] No Layer 8 identity-carrier evidence found."
            )

    else:
        output.append("[FAIL] risk_manager.py not found")

    # ------------------------------------------------------------------
    # 5. GLOBAL DECISION TRACE REFERENCES
    # ------------------------------------------------------------------

    output.append(banner("5. GLOBAL DECISION TRACE REFERENCE DISCOVERY"))

    relevant = []

    for path in files:

        if path in {
            decision_trace,
            signal_manager,
            risk_manager,
        }:
            continue

        findings = find_terms(
            path,
            [
                "decision_trace_id",
                "decision_artifact_id",
                "lifecycle_trace_id",
            ],
        )

        if findings:
            relevant.append((path, findings))

    output.append(
        f"Files containing explicit DecisionTrace identity references: "
        f"{len(relevant)}"
    )

    for path, findings in relevant:

        output.append(f"\nFILE: {path}")

        for line, term, context in findings[:20]:

            output.append(
                f"  L{line} [{term}] {context}"
            )

    # ------------------------------------------------------------------
    # 6. STATIC PRODUCER/CONSUMER CONTRACT
    # ------------------------------------------------------------------

    output.append(banner("6. STATIC PRODUCER → CONSUMER CONTRACT"))

    output.append(
        "Required B1 carrier:"
    )

    output.append(
        "Layer 19 DecisionTrace"
        " -> decision_trace_id"
        " -> Layer 7 SIGNAL_GENERATED_EVENT"
        " -> Layer 8 risk consumer"
    )

    output.append(
        "\nRequired properties:"
    )

    output.append(
        "1. decision_trace_id originates from authoritative DecisionTrace."
    )
    output.append(
        "2. Layer 7 does not reconstruct the identity from timestamp/symbol/"
        "prediction/execution identity."
    )
    output.append(
        "3. SIGNAL_GENERATED_EVENT carries the exact decision_trace_id."
    )
    output.append(
        "4. Layer 8 consumes the carried identity."
    )
    output.append(
        "5. Layer 8 must reject missing identity rather than fabricate one."
    )

    # ------------------------------------------------------------------
    # 7. FORENSIC CONCLUSION
    # ------------------------------------------------------------------

    output.append(banner("7. FORENSIC CONCLUSION"))

    output.append(
        "[STATIC-ONLY] This audit does not start the application."
    )
    output.append(
        "[STATIC-ONLY] No broker is contacted."
    )
    output.append(
        "[STATIC-ONLY] No WebSocket is started."
    )
    output.append(
        "[STATIC-ONLY] No market data is requested."
    )

    output.append("")
    output.append(
        "[NEXT GATE]"
    )
    output.append(
        "If the exact decision_trace_id carrier is proven through "
        "Layer 7 → Layer 8, proceed to the next static B1 acceptance test."
    )
    output.append(
        "If it is not proven, STOP and remediate the producer/carrier "
        "before any live application launch."
    )

    output.append("")
    output.append(
        "IMPORTANT: Do NOT modify production code based solely on this "
        "audit output."
    )

    OUTPUT_FILE.write_text(
        "\n".join(output),
        encoding="utf-8",
    )

    print("\n".join(output))

    print("\n[DONE]")
    print(f"Output saved to:")
    print(OUTPUT_FILE)
    print("[DONE] READ-ONLY — no runtime/broker/application startup.")


if __name__ == "__main__":
    main()