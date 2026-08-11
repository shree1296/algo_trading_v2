#!/usr/bin/env python3

"""
PHASE 2C B5 — EXACT EVENGINE WIRING SOURCE EXTRACTOR

Purpose
-------
After the forensic analysis has identified the likely files, this script
extracts the exact production source needed to make the B5 DI decision.

It does NOT modify production code.

It does NOT create an EVEngine.

It does NOT create an entry_price.

It does NOT run the application.

It produces one TXT file containing:

1. Complete EVRepository source
2. Complete EVEngine source
3. Complete SignalManager source
4. Complete SignalRuntime source
5. Relevant lifecycle.py construction context
6. Every production EVEngine(...) construction
7. Every production EVRepository(...) construction
8. Every production SignalManager(...) construction
9. Every production SignalRuntime(...) construction
10. EVEngine.compute_ev() call sites
11. Imports/dependency evidence
12. CapitalEngine construction context
13. RiskEngine construction context

Tests and tools are excluded from the production-construction search.

Output:
    PHASE2C_B5_EXACT_WIRING_SOURCES.txt
"""

from __future__ import annotations

import re
import sys
from pathlib import Path
from datetime import datetime
from typing import Iterable, List


# ============================================================
# Configuration
# ============================================================

DEFAULT_ROOT = Path(".")

DEFAULT_OUTPUT = Path(
    "PHASE2C_B5_EXACT_WIRING_SOURCES.txt"
)

TARGET_FILES = [
    Path("backend_v2/layer19_capital/ev_repository.py"),
    Path("backend_v2/layer19_capital/ev_engine.py"),
    Path("backend_v2/layer19_capital/decision_trace.py"),
    Path("backend_v2/layer7_signals/signal_manager.py"),
    Path("backend_v2/layer7_signals/signal_runtime.py"),
    Path("backend_v2/core/lifecycle.py"),
    Path("backend_v2/layer19_capital/capital_engine.py"),
    Path("backend_v2/layer8_risk/risk_engine.py"),
]


# ============================================================
# Helpers
# ============================================================

def normalize(path: Path) -> str:
    return str(path).replace("\\", "/")


def is_python_file(path: Path) -> bool:
    return (
        path.is_file()
        and path.suffix.lower() == ".py"
    )


def should_skip(path: Path) -> bool:
    """
    Skip generated/cache/vendor/test material for production
    construction analysis.
    """

    parts = {
        p.lower()
        for p in path.parts
    }

    skip_names = {
        "__pycache__",
        ".git",
        ".venv",
        "venv",
        "node_modules",
        "site-packages",
        "dist",
        "build",
    }

    return bool(parts & skip_names)


def production_source_files(
    root: Path,
) -> Iterable[Path]:

    backend = root / "backend_v2"

    if not backend.exists():
        return []

    files = []

    for path in backend.rglob("*.py"):

        if should_skip(path):
            continue

        lower_parts = {
            p.lower()
            for p in path.parts
        }

        # Exclude tests from production construction search.
        if (
            "tests" in lower_parts
            or "test" in path.name.lower()
        ):
            continue

        files.append(path)

    return files


def read_text(path: Path) -> str:

    try:
        return path.read_text(
            encoding="utf-8",
            errors="replace",
        )
    except Exception as exc:
        return (
            f"<< READ ERROR: {exc} >>"
        )


def write_file_section(
    output: List[str],
    root: Path,
    path: Path,
) -> None:

    relative = path

    try:
        relative = path.relative_to(root)
    except ValueError:
        pass

    output.append("")
    output.append("=" * 100)
    output.append(
        f"FILE: {normalize(relative)}"
    )
    output.append("=" * 100)
    output.append("")

    if not path.exists():
        output.append(
            "<< FILE NOT FOUND >>"
        )
        return

    text = read_text(path)

    lines = text.splitlines()

    for index, line in enumerate(
        lines,
        start=1,
    ):
        output.append(
            f"{index:05d} | {line}"
        )


def matching_lines(
    text: str,
    patterns: Iterable[str],
) -> List[tuple[int, str]]:

    compiled = [
        re.compile(
            pattern,
            re.IGNORECASE,
        )
        for pattern in patterns
    ]

    results = []

    for number, line in enumerate(
        text.splitlines(),
        start=1,
    ):

        if any(
            regex.search(line)
            for regex in compiled
        ):
            results.append(
                (number, line)
            )

    return results


def context(
    text: str,
    line_number: int,
    before: int = 15,
    after: int = 20,
) -> List[str]:

    lines = text.splitlines()

    index = line_number - 1

    start = max(
        0,
        index - before,
    )

    end = min(
        len(lines),
        index + after + 1,
    )

    result = []

    for number in range(
        start,
        end,
    ):
        result.append(
            f"{number + 1:05d} | {lines[number]}"
        )

    return result


def search_production(
    root: Path,
    patterns: Iterable[str],
) -> List[tuple[str, int, str]]:

    results = []

    for path in production_source_files(root):

        text = read_text(path)

        for line_number, line in matching_lines(
            text,
            patterns,
        ):

            results.append(
                (
                    normalize(
                        path.relative_to(root)
                    ),
                    line_number,
                    line,
                )
            )

    return results


# ============================================================
# Main
# ============================================================

def main() -> int:

    root = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else DEFAULT_ROOT
    )

    output_path = (
        Path(sys.argv[2])
        if len(sys.argv) > 2
        else DEFAULT_OUTPUT
    )

    root = root.resolve()

    output: List[str] = []

    def add(value: str = ""):
        output.append(value)

    # ========================================================
    # Header
    # ========================================================

    add("=" * 100)
    add(
        "PHASE 2C B5 — EXACT CANONICAL EVENGINE WIRING SOURCE EXTRACTION"
    )
    add("=" * 100)
    add()

    add(
        f"Repository root:"
    )
    add(
        f"    {root}"
    )

    add()

    add(
        "Generated:"
    )
    add(
        f"    {datetime.now().isoformat(timespec='seconds')}"
    )

    add()

    add(
        "MODE:"
    )
    add(
        "    READ-ONLY"
    )

    add()

    add(
        "PRODUCTION FILES MODIFIED:"
    )
    add(
        "    NONE"
    )

    # ========================================================
    # 1. Complete target files
    # ========================================================

    add()
    add("=" * 100)
    add("1. COMPLETE TARGET SOURCE FILES")
    add("=" * 100)

    for relative_path in TARGET_FILES:

        path = root / relative_path

        write_file_section(
            output,
            root,
            path,
        )

    # ========================================================
    # 2. EVEngine construction search
    # ========================================================

    add()
    add("=" * 100)
    add("2. PRODUCTION EVENGINE CONSTRUCTION SEARCH")
    add("=" * 100)
    add()

    ev_results = search_production(
        root,
        [
            r"\bEVEngine\s*\(",
            r"\bEVEngine\s*=",
        ],
    )

    if not ev_results:
        add(
            "NO PRODUCTION EVENGINE CONSTRUCTION FOUND"
        )
    else:

        add(
            f"FOUND {len(ev_results)} PRODUCTION MATCHES"
        )
        add()

        for path, line, source in ev_results:

            add(
                f"{path}:{line}"
            )
            add(
                f"    {source.strip()}"
            )

    # ========================================================
    # 3. EVRepository construction search
    # ========================================================

    add()
    add("=" * 100)
    add("3. PRODUCTION EVREPOSITORY CONSTRUCTION SEARCH")
    add("=" * 100)
    add()

    repo_results = search_production(
        root,
        [
            r"\bEVRepository\s*\(",
            r"\bEVRepository\s*=",
        ],
    )

    if not repo_results:
        add(
            "NO PRODUCTION EVREPOSITORY CONSTRUCTION FOUND"
        )
    else:

        add(
            f"FOUND {len(repo_results)} PRODUCTION MATCHES"
        )
        add()

        for path, line, source in repo_results:

            add(
                f"{path}:{line}"
            )
            add(
                f"    {source.strip()}"
            )

    # ========================================================
    # 4. SignalManager construction
    # ========================================================

    add()
    add("=" * 100)
    add("4. PRODUCTION SIGNALMANAGER CONSTRUCTION SEARCH")
    add("=" * 100)
    add()

    signal_manager_results = search_production(
        root,
        [
            r"\bSignalManager\s*\(",
        ],
    )

    if not signal_manager_results:
        add(
            "NO PRODUCTION SIGNALMANAGER CONSTRUCTION FOUND"
        )
    else:

        add(
            f"FOUND {len(signal_manager_results)} PRODUCTION MATCHES"
        )
        add()

        for path, line, source in signal_manager_results:

            add(
                f"{path}:{line}"
            )
            add(
                f"    {source.strip()}"
            )

            file_path = root / path
            file_text = read_text(file_path)

            add()
            add(
                "    ---- CONTEXT ----"
            )

            for context_line in context(
                file_text,
                line,
                before=20,
                after=30,
            ):
                add(
                    f"    {context_line}"
                )

            add(
                "    ---- END CONTEXT ----"
            )
            add()

    # ========================================================
    # 5. SignalRuntime construction
    # ========================================================

    add()
    add("=" * 100)
    add("5. PRODUCTION SIGNALRUNTIME CONSTRUCTION SEARCH")
    add("=" * 100)
    add()

    signal_runtime_results = search_production(
        root,
        [
            r"\bSignalRuntime\s*\(",
        ],
    )

    if not signal_runtime_results:
        add(
            "NO PRODUCTION SIGNALRUNTIME CONSTRUCTION FOUND"
        )
    else:

        add(
            f"FOUND {len(signal_runtime_results)} PRODUCTION MATCHES"
        )
        add()

        for path, line, source in signal_runtime_results:

            add(
                f"{path}:{line}"
            )
            add(
                f"    {source.strip()}"
            )

            file_path = root / path
            file_text = read_text(file_path)

            add()
            add(
                "    ---- CONTEXT ----"
            )

            for context_line in context(
                file_text,
                line,
                before=20,
                after=30,
            ):
                add(
                    f"    {context_line}"
                )

            add(
                "    ---- END CONTEXT ----"
            )
            add()

    # ========================================================
    # 6. compute_ev calls
    # ========================================================

    add()
    add("=" * 100)
    add("6. PRODUCTION compute_ev() CALL SEARCH")
    add("=" * 100)
    add()

    compute_results = search_production(
        root,
        [
            r"\.compute_ev\s*\(",
        ],
    )

    if not compute_results:
        add(
            "NO PRODUCTION compute_ev() CALL FOUND"
        )
    else:

        add(
            f"FOUND {len(compute_results)} PRODUCTION MATCHES"
        )
        add()

        for path, line, source in compute_results:

            add(
                f"{path}:{line}"
            )
            add(
                f"    {source.strip()}"
            )

            file_path = root / path
            file_text = read_text(file_path)

            add()
            add(
                "    ---- CONTEXT ----"
            )

            for context_line in context(
                file_text,
                line,
                before=12,
                after=25,
            ):
                add(
                    f"    {context_line}"
                )

            add(
                "    ---- END CONTEXT ----"
            )
            add()

    # ========================================================
    # 7. Dependency assignment/search
    # ========================================================

    add()
    add("=" * 100)
    add("7. EVENGINE / EVREPOSITORY DEPENDENCY ASSIGNMENT SEARCH")
    add("=" * 100)
    add()

    dependency_results = search_production(
        root,
        [
            r"\bev_engine\s*=",
            r"\bev_repository\s*=",
            r"\brepository\s*=\s*.*ev",
            r"\bev_engine\s*:",
            r"\bev_repository\s*:",
        ],
    )

    if not dependency_results:
        add(
            "NO DIRECT DEPENDENCY ASSIGNMENTS FOUND"
        )
    else:

        for path, line, source in dependency_results:

            add(
                f"{path}:{line}"
            )
            add(
                f"    {source.strip()}"
            )

    # ========================================================
    # 8. CapitalEngine
    # ========================================================

    add()
    add("=" * 100)
    add("8. CAPITALENGINE CONSTRUCTION / EV DEPENDENCY")
    add("=" * 100)
    add()

    capital_results = search_production(
        root,
        [
            r"\bCapitalEngine\s*\(",
            r"\bev_engine\b",
        ],
    )

    for path, line, source in capital_results:

        # Focus this section on capital-related files.
        if (
            "capital" not in path.lower()
            and "lifecycle" not in path.lower()
        ):
            continue

        add(
            f"{path}:{line}"
        )
        add(
            f"    {source.strip()}"
        )

    # ========================================================
    # 9. RiskEngine
    # ========================================================

    add()
    add("=" * 100)
    add("9. RISKENGINE CONSTRUCTION / EV DEPENDENCY")
    add("=" * 100)
    add()

    risk_results = search_production(
        root,
        [
            r"\bRiskEngine\s*\(",
            r"\bev_engine\b",
        ],
    )

    for path, line, source in risk_results:

        if (
            "risk" not in path.lower()
            and "lifecycle" not in path.lower()
        ):
            continue

        add(
            f"{path}:{line}"
        )
        add(
            f"    {source.strip()}"
        )

    # ========================================================
    # 10. Imports
    # ========================================================

    add()
    add("=" * 100)
    add("10. PRODUCTION EVENGINE / EVREPOSITORY IMPORTS")
    add("=" * 100)
    add()

    import_results = search_production(
        root,
        [
            r"from .*ev_engine import",
            r"import .*ev_engine",
            r"from .*ev_repository import",
            r"import .*ev_repository",
        ],
    )

    if not import_results:
        add(
            "NO IMPORT MATCHES FOUND"
        )
    else:

        for path, line, source in import_results:
            add(
                f"{path}:{line}"
            )
            add(
                f"    {source.strip()}"
            )

    # ========================================================
    # 11. Decision artifact identity
    # ========================================================

    add()
    add("=" * 100)
    add("11. DECISION ARTIFACT IDENTITY IMPLEMENTATION EVIDENCE")
    add("=" * 100)
    add()

    identity_results = search_production(
        root,
        [
            r"\bdecision_artifact_id\b",
            r"\btrace_id\b",
            r"uuid\.uuid4",
            r"uuid4\(",
        ],
    )

    if not identity_results:
        add(
            "NO PRODUCTION IDENTITY MATCHES FOUND"
        )
    else:

        for path, line, source in identity_results:

            # Keep this section manageable.
            if (
                "test" in path.lower()
                or "tests" in path.lower()
            ):
                continue

            add(
                f"{path}:{line}"
            )
            add(
                f"    {source.strip()}"
            )

    # ========================================================
    # 12. Final assessment
    # ========================================================

    add()
    add("=" * 100)
    add("12. NEXT-MANUAL-REVIEW CHECKLIST")
    add("=" * 100)
    add()

    checklist = [
        "Identify the SINGLE production EVRepository() constructor.",
        "Identify the SINGLE production EVEngine(...) constructor.",
        "Identify the exact EVEngine(repository=...) relationship.",
        "Identify the exact SignalManager(...) construction.",
        "Identify the exact SignalRuntime(...) construction.",
        "Determine whether lifecycle.py is the actual application bootstrap.",
        "Determine whether another application/container module owns service construction.",
        "Confirm how EVEngine reaches CapitalEngine.",
        "Confirm SignalManager currently has no EVEngine.",
        "Confirm SignalRuntime currently has no EVEngine.",
        "Confirm compute_ev(payload) currently accepts only payload or has another signature.",
        "Confirm how DecisionTrace.trace_id is currently generated.",
        "Confirm whether opportunity_id currently becomes trace_id.",
        "Confirm whether explicit decision_artifact_id is already supported by production EVEngine.",
        "Identify the smallest backward-compatible EVEngine identity change.",
        "Identify the smallest SignalManager constructor change.",
        "Identify the smallest SignalRuntime constructor change.",
        "Identify the smallest bootstrap change.",
        "Confirm EVRepository remains unchanged.",
        "Confirm CapitalEngine remains unchanged.",
        "Confirm RiskEngine remains unchanged.",
    ]

    for index, item in enumerate(
        checklist,
        start=1,
    ):
        add(
            f"{index:02d}. [ ] {item}"
        )

    add()
    add("=" * 100)
    add("13. IMPLEMENTATION STATUS")
    add("=" * 100)
    add()

    add(
        "STATUS:"
    )
    add(
        "    NOT AUTHORIZED FOR CODE MODIFICATION"
    )
    add()

    add(
        "REASON:"
    )
    add(
        "    Exact canonical production EVEngine construction and "
        "bootstrap ownership must be confirmed first."
    )
    add()

    add(
        "ENTRY PRICE:"
    )
    add(
        "    NO PRODUCTION VALUE CREATED"
    )
    add()

    add(
        "STRATEGY CALLER:"
    )
    add(
        "    NONE"
    )
    add()

    add(
        "EVREPOSITORY:"
    )
    add(
        "    EXPECTED UNMODIFIED"
    )
    add()

    add(
        "CAPITALENGINE:"
    )
    add(
        "    UNCHANGED"
    )
    add()

    add(
        "RISKENGINE:"
    )
    add(
        "    UNCHANGED"
    )

    # ========================================================
    # Write output
    # ========================================================

    output_path = (
        output_path
        if output_path.is_absolute()
        else root / output_path
    )

    output_path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    output_path.write_text(
        "\n".join(output),
        encoding="utf-8",
    )

    print()
    print("=" * 80)
    print("PHASE 2C B5 — EXACT WIRING EXTRACTION COMPLETE")
    print("=" * 80)
    print()
    print(
        f"Repository: {root}"
    )
    print(
        f"Output:     {output_path}"
    )
    print()
    print(
        "Production source files were NOT modified."
    )
    print()
    print(
        "Send/upload:"
    )
    print(
        "    PHASE2C_B5_EXACT_WIRING_SOURCES.txt"
    )
    print()
    print(
        "Do not modify production code yet."
    )
    print("=" * 80)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())