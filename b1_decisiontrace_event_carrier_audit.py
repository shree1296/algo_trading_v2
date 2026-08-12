from __future__ import annotations

import ast
from pathlib import Path


ROOT = Path(__file__).resolve().parent
OUTPUT = ROOT / "b1_decisiontrace_event_carrier_audit_output.txt"


TARGET_DIRS = [
    ROOT / "backend_v2",
]


EVENTS = [
    "SIGNAL_GENERATED_EVENT",
    "EXECUTION_CREATED_EVENT",
    "ORDER_SUBMITTED_EVENT",
    "ORDER_FILLED_EVENT",
    "POSITION_OPENED_EVENT",
    "POSITION_CLOSED_EVENT",
    "PREDICTION_EVALUATED_EVENT",
    "OUTCOME_RECORDED_EVENT",
    "OUTCOME_RESOLVED_EVENT",
]


IDENTITIES = [
    "decision_trace_id",
    "decision_artifact_id",
    "trace_id",
    "lifecycle_trace_id",
    "execution_identity",
    "prediction_id",
    "order_id",
    "broker_order_id",
    "exchange_order_id",
]


def py_files():
    for directory in TARGET_DIRS:
        if not directory.exists():
            continue

        yield from directory.rglob("*.py")


def rel(path: Path) -> str:
    try:
        return str(path.relative_to(ROOT))
    except ValueError:
        return str(path)


def text(path: Path) -> str:
    return path.read_text(
        encoding="utf-8",
        errors="replace",
    )


def print_section(fh, title):
    fh.write("\n")
    fh.write("=" * 120 + "\n")
    fh.write(title + "\n")
    fh.write("=" * 120 + "\n")


def source_segment(node):
    try:
        return ast.unparse(node)
    except Exception:
        return "<unparseable>"


def call_name(node):
    if isinstance(node.func, ast.Name):
        return node.func.id

    if isinstance(node.func, ast.Attribute):
        return node.func.attr

    return ""


def inspect_file(path: Path):
    try:
        tree = ast.parse(
            text(path),
            filename=str(path),
        )
    except SyntaxError:
        return None

    return tree


def event_calls(path: Path):
    tree = inspect_file(path)

    if tree is None:
        return []

    results = []

    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue

        source = source_segment(node)

        for event in EVENTS:
            if event not in source:
                continue

            results.append(
                {
                    "line": node.lineno,
                    "event": event,
                    "source": source,
                    "function": call_name(node),
                }
            )

    return results


def identity_context(path: Path, event_line: int):
    lines = text(path).splitlines()

    start = max(0, event_line - 8)
    end = min(len(lines), event_line + 12)

    output = []

    for index in range(start, end):
        marker = (
            ">>>"
            if index + 1 == event_line
            else "   "
        )

        output.append(
            f"{marker} "
            f"{index + 1:5}: "
            f"{lines[index]}"
        )

    return "\n".join(output)


def identities_near_event(path: Path, line: int):
    lines = text(path).splitlines()

    start = max(0, line - 15)
    end = min(len(lines), line + 15)

    found = []

    for index in range(start, end):
        current = lines[index]

        for identity in IDENTITIES:
            if identity in current:
                found.append(
                    (
                        index + 1,
                        identity,
                        current.strip(),
                    )
                )

    return found


def main():
    files = list(py_files())

    print()
    print("# B1 DECISION-TRACE EVENT CARRIER AUDIT")
    print()
    print(f"Repository : {ROOT}")
    print(f"Output     : {OUTPUT}")
    print("MODE       : READ-ONLY")
    print("MARKET     : SAFE")
    print("RUNTIME    : NOT STARTED")
    print("BROKER     : NOT CONTACTED")
    print("WEBSOCKET  : NOT STARTED")
    print()

    with OUTPUT.open(
        "w",
        encoding="utf-8",
    ) as fh:

        fh.write(
            "B1 DECISION-TRACE EVENT CARRIER AUDIT\n"
        )

        fh.write(
            "=" * 120 + "\n"
        )

        fh.write(
            f"Repository: {ROOT}\n"
        )

        fh.write(
            "MODE: READ-ONLY\n"
        )

        fh.write(
            "MARKET SAFETY: ENABLED\n"
        )

        fh.write(
            "NO APPLICATION START\n"
        )

        fh.write(
            "NO BROKER ACCESS\n"
        )

        fh.write(
            "NO WEBSOCKET START\n"
        )

        fh.write(
            "NO MARKET DATA ACCESS\n"
        )

        fh.write(
            f"PYTHON FILES INSPECTED: {len(files)}\n"
        )

        # ==============================================================
        # 1. EVENT PRODUCERS / CONSUMERS
        # ==============================================================

        print_section(
            fh,
            "1. EVENT PRODUCER / CONSUMER DISCOVERY",
        )

        event_summary = {
            event: []
            for event in EVENTS
        }

        for path in files:
            results = event_calls(path)

            for result in results:
                event_summary[
                    result["event"]
                ].append(
                    (
                        path,
                        result,
                    )
                )

        for event in EVENTS:
            fh.write(
                f"\n[{event}]\n"
            )

            matches = event_summary[event]

            if not matches:
                fh.write(
                    "  [NOT FOUND]\n"
                )
                continue

            for path, result in matches:
                fh.write(
                    f"  FILE: {rel(path)} "
                    f"L{result['line']}\n"
                )

                fh.write(
                    f"  CALL: {result['function']}\n"
                )

                fh.write(
                    f"  SOURCE: {result['source']}\n"
                )

        # ==============================================================
        # 2. EVENT PAYLOAD IDENTITY CARRIER
        # ==============================================================

        print_section(
            fh,
            "2. EVENT PAYLOAD IDENTITY CARRIER ANALYSIS",
        )

        for event in EVENTS:

            fh.write(
                f"\n### {event}\n"
            )

            matches = event_summary[event]

            if not matches:
                fh.write(
                    "[WARN] No producer/consumer reference found.\n"
                )
                continue

            for path, result in matches:

                line = result["line"]

                nearby = identities_near_event(
                    path,
                    line,
                )

                fh.write(
                    f"\nFILE: {rel(path)} "
                    f"L{line}\n"
                )

                if not nearby:
                    fh.write(
                        "  [WARNING] No identity field found "
                        "near event operation.\n"
                    )

                else:

                    seen = set()

                    for number, identity, source in nearby:

                        key = (
                            number,
                            identity,
                            source,
                        )

                        if key in seen:
                            continue

                        seen.add(key)

                        fh.write(
                            f"  L{number} "
                            f"[{identity}] "
                            f"{source}\n"
                        )

        # ==============================================================
        # 3. SIGNAL → RISK
        # ==============================================================

        print_section(
            fh,
            "3. SIGNAL_GENERATED_EVENT → LAYER 8 RISK CARRIER",
        )

        for path, result in event_summary[
            "SIGNAL_GENERATED_EVENT"
        ]:

            fh.write(
                f"\nFILE: {rel(path)} "
                f"L{result['line']}\n"
            )

            fh.write(
                identity_context(
                    path,
                    result["line"],
                )
            )

            fh.write("\n")

        risk_files = [
            ROOT / "backend_v2" / "layer8_risk" / "risk_manager.py",
            ROOT / "backend_v2" / "layer8_risk" / "risk_engine.py",
        ]

        for path in risk_files:

            if not path.exists():
                fh.write(
                    f"\n[MISSING] {rel(path)}\n"
                )
                continue

            fh.write(
                f"\nFILE: {rel(path)}\n"
            )

            for number, line in enumerate(
                text(path).splitlines(),
                start=1,
            ):

                if any(
                    identity in line
                    for identity in [
                        "decision_trace_id",
                        "trace_id",
                        "SIGNAL_GENERATED_EVENT",
                    ]
                ):
                    fh.write(
                        f"L{number}: "
                        f"{line.strip()}\n"
                    )

        # ==============================================================
        # 4. RISK → EXECUTION
        # ==============================================================

        print_section(
            fh,
            "4. LAYER 8 RISK → LAYER 9 EXECUTION CARRIER",
        )

        execution_files = [
            ROOT / "backend_v2" / "layer9_execution" / "execution_engine.py",
            ROOT / "backend_v2" / "layer9_execution" / "execution_manager.py",
            ROOT / "backend_v2" / "layer9_execution" / "order_builder.py",
            ROOT / "backend_v2" / "layer9_execution" / "order_status_tracker.py",
        ]

        for path in execution_files:

            if not path.exists():
                fh.write(
                    f"\n[MISSING] {rel(path)}\n"
                )
                continue

            fh.write(
                f"\nFILE: {rel(path)}\n"
            )

            for number, line in enumerate(
                text(path).splitlines(),
                start=1,
            ):

                if any(
                    identity in line
                    for identity in IDENTITIES
                ):

                    fh.write(
                        f"L{number}: "
                        f"{line.strip()}\n"
                    )

        # ==============================================================
        # 5. EXECUTION → POSITION OPENED
        # ==============================================================

        print_section(
            fh,
            "5. EXECUTION → POSITION_OPENED_EVENT CARRIER",
        )

        path = (
            ROOT
            / "backend_v2"
            / "layer9_execution"
            / "execution_manager.py"
        )

        if path.exists():

            lines = text(path).splitlines()

            for number, line in enumerate(
                lines,
                start=1,
            ):

                if "POSITION_OPENED_EVENT" not in line:
                    continue

                fh.write(
                    f"\nL{number}: {line.strip()}\n"
                )

                fh.write(
                    identity_context(
                        path,
                        number,
                    )
                )

                fh.write("\n")

        # ==============================================================
        # 6. POSITION → PREDICTION
        # ==============================================================

        print_section(
            fh,
            "6. POSITION_OPENED_EVENT → PREDICTION CARRIER",
        )

        path = (
            ROOT
            / "backend_v2"
            / "layer10_outcomes"
            / "prediction_lifecycle_manager.py"
        )

        if path.exists():

            lines = text(path).splitlines()

            for number, line in enumerate(
                lines,
                start=1,
            ):

                if (
                    "POSITION_OPENED_EVENT" in line
                    or any(
                        identity in line
                        for identity in [
                            "decision_trace_id",
                            "execution_identity",
                            "trace_id",
                            "prediction_id",
                        ]
                    )
                ):
                    fh.write(
                        f"L{number}: "
                        f"{line.strip()}\n"
                    )

        # ==============================================================
        # 7. PREDICTION → OUTCOME
        # ==============================================================

        print_section(
            fh,
            "7. PREDICTION → OUTCOME CARRIER",
        )

        outcome_files = [
            ROOT / "backend_v2" / "layer10_outcomes" / "outcome_evaluator.py",
            ROOT / "backend_v2" / "layer10_outcomes" / "outcome_runtime.py",
            ROOT / "backend_v2" / "layer10_outcomes" / "outcome_manager.py",
        ]

        for path in outcome_files:

            if not path.exists():
                fh.write(
                    f"\n[MISSING] {rel(path)}\n"
                )
                continue

            fh.write(
                f"\nFILE: {rel(path)}\n"
            )

            for number, line in enumerate(
                text(path).splitlines(),
                start=1,
            ):

                if any(
                    identity in line
                    for identity in [
                        "decision_trace_id",
                        "execution_identity",
                        "trace_id",
                        "prediction_id",
                    ]
                ):
                    fh.write(
                        f"L{number}: "
                        f"{line.strip()}\n"
                    )

        # ==============================================================
        # 8. OUTCOME → LEARNING
        # ==============================================================

        print_section(
            fh,
            "8. OUTCOME → LEARNING DATASET CARRIER",
        )

        learning_files = [
            ROOT
            / "backend_v2"
            / "layer10_outcomes"
            / "learning_dataset_builder.py",

            ROOT
            / "backend_v2"
            / "layer10_outcomes"
            / "outcome_runtime.py",
        ]

        for path in learning_files:

            if not path.exists():
                fh.write(
                    f"\n[MISSING] {rel(path)}\n"
                )
                continue

            fh.write(
                f"\nFILE: {rel(path)}\n"
            )

            for number, line in enumerate(
                text(path).splitlines(),
                start=1,
            ):

                if any(
                    identity in line
                    for identity in IDENTITIES
                ):

                    fh.write(
                        f"L{number}: "
                        f"{line.strip()}\n"
                    )

        # ==============================================================
        # 9. ILLEGAL RECONSTRUCTION PATTERNS
        # ==============================================================

        print_section(
            fh,
            "9. DECISION TRACE RECONSTRUCTION / SUBSTITUTION SCAN",
        )

        forbidden = [
            "lifecycle_trace_id",
            "candidate_id",
            "opportunity_id",
            "timestamp",
            "ltp",
            "spot",
            "entry_price",
            "prediction_id",
            "execution_identity",
        ]

        decision_files = [
            ROOT / "backend_v2" / "layer7_signals",
            ROOT / "backend_v2" / "layer8_risk",
            ROOT / "backend_v2" / "layer9_execution",
            ROOT / "backend_v2" / "layer10_outcomes",
        ]

        for directory in decision_files:

            if not directory.exists():
                continue

            for path in directory.rglob("*.py"):

                lines = text(path).splitlines()

                for number, line in enumerate(
                    lines,
                    start=1,
                ):

                    if (
                        "decision_trace_id" not in line
                        and "decision_artifact_id" not in line
                    ):
                        continue

                    suspicious = [
                        term
                        for term in forbidden
                        if term in line
                    ]

                    if suspicious:

                        fh.write(
                            f"\nFILE: {rel(path)} "
                            f"L{number}\n"
                        )

                        fh.write(
                            f"  SUSPICIOUS TERMS: "
                            f"{', '.join(suspicious)}\n"
                        )

                        fh.write(
                            f"  {line.strip()}\n"
                        )

        # ==============================================================
        # 10. FINAL MATRIX
        # ==============================================================

        print_section(
            fh,
            "10. B1 DECISION TRACE CARRIER MATRIX",
        )

        stages = [
            (
                "Layer 7",
                "SIGNAL_GENERATED_EVENT",
                "decision_trace_id",
            ),
            (
                "Layer 8",
                "risk decision / allocation",
                "decision_trace_id",
            ),
            (
                "Layer 9",
                "EXECUTION_CREATED_EVENT / POSITION_OPENED_EVENT",
                "decision_trace_id",
            ),
            (
                "Layer 10",
                "prediction",
                "decision_trace_id",
            ),
            (
                "Layer 10",
                "outcome",
                "decision_trace_id",
            ),
            (
                "B5",
                "learning dataset",
                "decision_trace_id",
            ),
        ]

        for stage, event, identity in stages:

            fh.write(
                f"{stage:<12} | "
                f"{event:<55} | "
                f"{identity}\n"
            )

        # ==============================================================
        # 11. CONCLUSION
        # ==============================================================

        print_section(
            fh,
            "11. FORENSIC CONCLUSION",
        )

        fh.write(
            "This audit is static-only.\n"
        )

        fh.write(
            "No runtime was started.\n"
        )

        fh.write(
            "No broker was contacted.\n"
        )

        fh.write(
            "No websocket was started.\n"
        )

        fh.write(
            "No market data was requested.\n\n"
        )

        fh.write(
            "The purpose is to establish whether the authoritative "
            "DecisionTrace identity is physically carried through "
            "the event payload chain rather than reconstructed "
            "from another identity.\n\n"
        )

        fh.write(
            "Do NOT modify production code based solely on this scan. "
            "The next remediation decision must be based on the "
            "specific producer/consumer evidence recorded above.\n"
        )

    print()
    print(
        f"[DONE] Output saved to:\n{OUTPUT}"
    )
    print(
        "[DONE] READ-ONLY — no runtime/broker/application startup."
    )
    print()


if __name__ == "__main__":
    main()