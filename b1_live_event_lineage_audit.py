from __future__ import annotations

import ast
import re
from pathlib import Path


ROOT = Path(__file__).resolve().parent
OUTPUT = ROOT / "b1_live_event_lineage_audit_output.txt"


TARGET_DIRS = [
    ROOT / "backend_v2" / "layer5_scanners",
    ROOT / "backend_v2" / "layer6_probability",
    ROOT / "backend_v2" / "layer7_signals",
    ROOT / "backend_v2" / "layer8_risk",
    ROOT / "backend_v2" / "layer9_execution",
    ROOT / "backend_v2" / "layer10_outcomes",
    ROOT / "backend_v2" / "layer19_capital",
    ROOT / "backend_v2" / "core",
    ROOT / "governance",
]


IDENTITY_TERMS = [
    "decision_trace_id",
    "decision_artifact_id",
    "lifecycle_trace_id",
    "execution_identity",
    "prediction_id",
    "allocation_id",
    "allocation_identity",
    "order_id",
    "trace_id",
]


EVENT_TERMS = [
    "SIGNAL_GENERATED_EVENT",
    "POSITION_OPENED_EVENT",
    "POSITION_CLOSED_EVENT",
    "EXECUTION",
    "EXECUTION_EVENT",
    "ORDER",
    "ALLOCATION",
    "OUTCOME",
    "PREDICTION_EVALUATED_EVENT",
]


def python_files():
    seen = set()

    for directory in TARGET_DIRS:
        if not directory.exists():
            continue

        for path in directory.rglob("*.py"):
            if path.is_file() and path not in seen:
                seen.add(path)
                yield path


def rel(path: Path) -> str:
    try:
        return str(path.relative_to(ROOT))
    except ValueError:
        return str(path)


def read_text(path: Path) -> str:
    return path.read_text(
        encoding="utf-8",
        errors="replace",
    )


def line_matches(path: Path, terms):
    text = read_text(path)
    results = []

    for number, line in enumerate(text.splitlines(), start=1):
        for term in terms:
            if term in line:
                results.append(
                    {
                        "line": number,
                        "term": term,
                        "text": line.strip(),
                    }
                )

    return results


def context(path: Path, line_number: int, radius: int = 5) -> str:
    lines = read_text(path).splitlines()

    start = max(0, line_number - radius - 1)
    end = min(len(lines), line_number + radius)

    output = []

    for index in range(start, end):
        marker = ">>>" if index + 1 == line_number else "   "
        output.append(
            f"{marker} {index + 1:5}: {lines[index]}"
        )

    return "\n".join(output)


def ast_constructors(path: Path):
    try:
        tree = ast.parse(read_text(path), filename=str(path))
    except SyntaxError as exc:
        return [
            {
                "type": "SYNTAX_ERROR",
                "line": exc.lineno,
                "text": str(exc),
            }
        ]

    results = []

    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            function_name = None

            if isinstance(node.func, ast.Name):
                function_name = node.func.id

            elif isinstance(node.func, ast.Attribute):
                function_name = node.func.attr

            if function_name == "DecisionTrace":
                results.append(
                    {
                        "type": "DecisionTrace constructor",
                        "line": node.lineno,
                        "text": "DecisionTrace(...)",
                    }
                )

    return results


def ast_assignments(path: Path):
    try:
        tree = ast.parse(read_text(path), filename=str(path))
    except SyntaxError:
        return []

    results = []

    for node in ast.walk(tree):
        if isinstance(node, ast.Assign):
            try:
                source = ast.unparse(node.value)
            except Exception:
                source = ""

            if any(
                term in source
                for term in IDENTITY_TERMS
            ):
                results.append(
                    {
                        "line": node.lineno,
                        "source": source,
                    }
                )

    return results


def search_exact(path: Path, pattern: str):
    text = read_text(path)
    matches = []

    for number, line in enumerate(text.splitlines(), start=1):
        if re.search(pattern, line, re.IGNORECASE):
            matches.append(
                (
                    number,
                    line.strip(),
                )
            )

    return matches


def write_header(fh, title):
    fh.write("\n")
    fh.write("=" * 115 + "\n")
    fh.write(title + "\n")
    fh.write("=" * 115 + "\n")


def main():
    files = list(python_files())

    print()
    print("# B1 LIVE EVENT LINEAGE CONTRACT AUDIT")
    print()
    print(f"Repository : {ROOT}")
    print(f"Output     : {OUTPUT}")
    print("MODE       : READ-ONLY")
    print("MARKET     : SAFE — NO RUNTIME / NO BROKER / NO APPLICATION START")
    print()
    print(f"Python files inspected: {len(files)}")

    with OUTPUT.open("w", encoding="utf-8") as fh:

        fh.write("B1 LIVE EVENT LINEAGE CONTRACT AUDIT\n")
        fh.write("=" * 115 + "\n")
        fh.write(f"Repository: {ROOT}\n")
        fh.write("MODE: READ-ONLY\n")
        fh.write("MARKET SAFETY: ENABLED\n")
        fh.write("NO APPLICATION START\n")
        fh.write("NO BROKER ACCESS\n")
        fh.write("NO WEBSOCKET START\n")
        fh.write("NO MARKET DATA ACCESS\n")
        fh.write(f"PYTHON FILES INSPECTED: {len(files)}\n")

        # --------------------------------------------------------------
        # 1. Identity references
        # --------------------------------------------------------------

        write_header(
            fh,
            "1. IDENTITY REFERENCES BY PRODUCTION FILE",
        )

        for path in files:
            matches = line_matches(
                path,
                IDENTITY_TERMS,
            )

            if not matches:
                continue

            fh.write(f"\nFILE: {rel(path)}\n")

            for item in matches:
                fh.write(
                    f"  L{item['line']} "
                    f"[{item['term']}] "
                    f"{item['text']}\n"
                )

        # --------------------------------------------------------------
        # 2. Event references
        # --------------------------------------------------------------

        write_header(
            fh,
            "2. EVENT REFERENCES BY PRODUCTION FILE",
        )

        for path in files:
            matches = line_matches(
                path,
                EVENT_TERMS,
            )

            if not matches:
                continue

            fh.write(f"\nFILE: {rel(path)}\n")

            for item in matches:
                fh.write(
                    f"  L{item['line']} "
                    f"[{item['term']}] "
                    f"{item['text']}\n"
                )

        # --------------------------------------------------------------
        # 3. DecisionTrace constructors
        # --------------------------------------------------------------

        write_header(
            fh,
            "3. DECISIONTRACE CONSTRUCTOR FORENSICS",
        )

        constructor_count = 0

        for path in files:
            results = ast_constructors(path)

            if not results:
                continue

            fh.write(f"\nFILE: {rel(path)}\n")

            for result in results:
                constructor_count += 1

                fh.write(
                    f"  L{result['line']} "
                    f"{result['type']} "
                    f"{result['text']}\n"
                )

        fh.write(
            f"\nTOTAL DecisionTrace constructor references: "
            f"{constructor_count}\n"
        )

        # --------------------------------------------------------------
        # 4. SIGNAL_GENERATED_EVENT
        # --------------------------------------------------------------

        write_header(
            fh,
            "4. SIGNAL_GENERATED_EVENT FORENSICS",
        )

        found_signal_event = False

        for path in files:
            matches = search_exact(
                path,
                r"SIGNAL_GENERATED_EVENT",
            )

            if not matches:
                continue

            found_signal_event = True

            fh.write(f"\nFILE: {rel(path)}\n")

            for number, line in matches:
                fh.write(
                    f"\nL{number}: {line}\n"
                )
                fh.write(
                    context(
                        path,
                        number,
                        radius=6,
                    )
                )
                fh.write("\n")

        if not found_signal_event:
            fh.write(
                "[WARN] SIGNAL_GENERATED_EVENT was not found "
                "in inspected Python files.\n"
            )

        # --------------------------------------------------------------
        # 5. Allocation references
        # --------------------------------------------------------------

        write_header(
            fh,
            "5. ALLOCATION IDENTITY / EVENT FORENSICS",
        )

        allocation_patterns = [
            r"allocation_id",
            r"allocation_identity",
            r"allocate",
            r"allocation",
        ]

        for path in files:
            local_seen = set()

            for pattern in allocation_patterns:
                for number, line in search_exact(path, pattern):
                    key = (number, line)

                    if key in local_seen:
                        continue

                    local_seen.add(key)

                    fh.write(
                        f"\nFILE: {rel(path)} "
                        f"L{number}\n"
                    )

                    fh.write(
                        context(
                            path,
                            number,
                            radius=4,
                        )
                    )

                    fh.write("\n")

        # --------------------------------------------------------------
        # 6. Execution identity
        # --------------------------------------------------------------

        write_header(
            fh,
            "6. EXECUTION IDENTITY FORENSICS",
        )

        for path in files:
            matches = search_exact(
                path,
                r"execution_identity",
            )

            if not matches:
                continue

            fh.write(f"\nFILE: {rel(path)}\n")

            for number, line in matches:
                fh.write(
                    f"\nL{number}: {line}\n"
                )
                fh.write(
                    context(
                        path,
                        number,
                        radius=5,
                    )
                )
                fh.write("\n")

        # --------------------------------------------------------------
        # 7. Outcome identity
        # --------------------------------------------------------------

        write_header(
            fh,
            "7. OUTCOME / PREDICTION LINEAGE FORENSICS",
        )

        outcome_patterns = [
            r"prediction_id",
            r"decision_trace_id",
            r"execution_identity",
            r"trace_id",
            r"lifecycle_trace_id",
        ]

        for path in files:
            found = []

            for pattern in outcome_patterns:
                for number, line in search_exact(path, pattern):
                    found.append(
                        (
                            number,
                            line,
                            pattern,
                        )
                    )

            if not found:
                continue

            # Only files whose path strongly suggests outcome/lifecycle
            # responsibility are highlighted here.
            path_text = rel(path).lower()

            if not any(
                token in path_text
                for token in [
                    "outcome",
                    "prediction",
                    "learning",
                    "execution",
                ]
            ):
                continue

            fh.write(f"\nFILE: {rel(path)}\n")

            seen = set()

            for number, line, pattern in found:
                key = (number, line)

                if key in seen:
                    continue

                seen.add(key)

                fh.write(
                    f"  L{number} "
                    f"[{pattern}] "
                    f"{line}\n"
                )

        # --------------------------------------------------------------
        # 8. Lifecycle trace service
        # --------------------------------------------------------------

        write_header(
            fh,
            "8. LIFECYCLE TRACE SERVICE FORENSICS",
        )

        lifecycle_candidates = [
            ROOT / "backend_v2" / "core" / "trace_id_service.py",
        ]

        for path in lifecycle_candidates:
            if not path.exists():
                fh.write(
                    f"[WARN] Missing expected file: {rel(path)}\n"
                )
                continue

            fh.write(f"\nFILE: {rel(path)}\n")

            text = read_text(path)

            for number, line in enumerate(
                text.splitlines(),
                start=1,
            ):
                if any(
                    term in line
                    for term in [
                        "trace_id",
                        "next_id",
                        "current",
                        "clear",
                    ]
                ):
                    fh.write(
                        f"  L{number}: {line.strip()}\n"
                    )

        # --------------------------------------------------------------
        # 9. AST assignment evidence
        # --------------------------------------------------------------

        write_header(
            fh,
            "9. IDENTITY ASSIGNMENT FORENSICS",
        )

        for path in files:
            results = ast_assignments(path)

            if not results:
                continue

            fh.write(f"\nFILE: {rel(path)}\n")

            for result in results:
                fh.write(
                    f"  L{result['line']}: "
                    f"{result['source']}\n"
                )

        # --------------------------------------------------------------
        # 10. High-risk forbidden inference patterns
        # --------------------------------------------------------------

        write_header(
            fh,
            "10. FORBIDDEN / INDIRECT IDENTITY INFERENCE SCAN",
        )

        inference_patterns = [
            r"lifecycle_trace_id.*decision_trace_id",
            r"decision_trace_id.*lifecycle_trace_id",
            r"trace_id.*opportunity_id",
            r"decision_trace_id.*opportunity_id",
            r"execution_identity.*trace_id",
            r"trace_id.*execution_identity",
            r"str\(.*timestamp",
            r"f['\"].*trace.*timestamp",
            r"\.split\(.*trace",
            r"\.replace\(.*trace",
            r"startswith\(.*trace",
            r"endswith\(.*trace",
        ]

        total_inference_hits = 0

        for path in files:
            local_hits = []

            for pattern in inference_patterns:
                matches = search_exact(
                    path,
                    pattern,
                )

                for number, line in matches:
                    local_hits.append(
                        (
                            number,
                            line,
                            pattern,
                        )
                    )

            if not local_hits:
                continue

            fh.write(f"\nFILE: {rel(path)}\n")

            seen = set()

            for number, line, pattern in local_hits:
                key = (
                    number,
                    line,
                    pattern,
                )

                if key in seen:
                    continue

                seen.add(key)
                total_inference_hits += 1

                fh.write(
                    f"  L{number} "
                    f"[PATTERN: {pattern}] "
                    f"{line}\n"
                )

        fh.write(
            f"\nTOTAL POSSIBLE INDIRECT-INFERENCE HITS: "
            f"{total_inference_hits}\n"
        )

        # --------------------------------------------------------------
        # 11. Required B1 lineage matrix
        # --------------------------------------------------------------

        write_header(
            fh,
            "11. B1 REQUIRED LINEAGE MATRIX — STATIC EVIDENCE",
        )

        matrix = [
            (
                "DecisionTrace producer",
                [
                    "EVEngine",
                    "DecisionTrace",
                    "decision_trace_id",
                ],
            ),
            (
                "Lifecycle correlation",
                [
                    "lifecycle_trace_id",
                    "trace_id_service",
                ],
            ),
            (
                "Layer 7 signal",
                [
                    "SIGNAL_GENERATED_EVENT",
                    "decision_trace_id",
                ],
            ),
            (
                "Layer 8 allocation",
                [
                    "allocation_id",
                    "decision_trace_id",
                ],
            ),
            (
                "Layer 9 execution",
                [
                    "execution_identity",
                    "decision_trace_id",
                ],
            ),
            (
                "Layer 10 outcome",
                [
                    "prediction_id",
                    "decision_trace_id",
                    "execution_identity",
                ],
            ),
        ]

        all_text = {}

        for path in files:
            all_text[rel(path)] = read_text(path).lower()

        for stage, terms in matrix:
            fh.write(f"\n[{stage}]\n")

            for term in terms:
                matching_files = [
                    filename
                    for filename, text in all_text.items()
                    if term.lower() in text
                ]

                if matching_files:
                    fh.write(
                        f"  [FOUND] {term}: "
                        f"{len(matching_files)} file(s)\n"
                    )

                    for filename in matching_files:
                        fh.write(
                            f"      - {filename}\n"
                        )
                else:
                    fh.write(
                        f"  [MISSING] {term}\n"
                    )

        # --------------------------------------------------------------
        # 12. Final conclusion
        # --------------------------------------------------------------

        write_header(
            fh,
            "12. FORENSIC CONCLUSION",
        )

        fh.write(
            "This audit is STATIC ONLY.\n"
            "No application runtime was started.\n"
            "No broker was contacted.\n"
            "No market data was requested.\n"
            "No websocket was started.\n\n"
        )

        fh.write(
            "The purpose is to establish the actual production "
            "identity/event lineage before any B1 modification.\n\n"
        )

        fh.write(
            "IMPORTANT: Presence of a term is NOT treated as proof "
            "of a valid contract. Context and producer/consumer "
            "ownership must be reviewed before implementation.\n"
        )

    print()
    print(f"[DONE] Output: {OUTPUT}")
    print(f"[DONE] Python files inspected: {len(files)}")
    print("[DONE] No runtime/broker/application startup performed.")
    print()


if __name__ == "__main__":
    main()