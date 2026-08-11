#!/usr/bin/env python3

"""
PHASE 2C B5 — EV WIRING FORENSIC REPORT ANALYZER

PURPOSE
-------
Analyze the previously generated:

    PHASE2C_B5_EV_WIRING_FORENSIC.txt

and produce a focused implementation-analysis report.

IMPORTANT
---------
This script DOES NOT:

    - modify production source files
    - modify the forensic TXT report
    - create production code
    - instantiate EVEngine
    - instantiate EVRepository
    - run application code
    - run tests
    - change architecture

It only analyzes the forensic report produced by:

    b5_find_ev_wiring_files.py

OUTPUT
------
    PHASE2C_B5_EV_WIRING_ANALYSIS.txt

The output identifies:

    - canonical EVRepository candidates
    - canonical EVEngine candidates
    - SignalManager construction
    - SignalRuntime construction
    - bootstrap candidates
    - compute_ev call sites
    - identity behavior
    - candidate modification files
    - protected files
    - contradictions
    - exact information still required before implementation
"""

from __future__ import annotations

import re
import sys
from collections import defaultdict
from datetime import datetime
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Tuple


# ============================================================
# Configuration
# ============================================================

DEFAULT_REPORT = Path("PHASE2C_B5_EV_WIRING_FORENSIC.txt")

DEFAULT_OUTPUT = Path("PHASE2C_B5_EV_WIRING_ANALYSIS.txt")


# ============================================================
# Utility functions
# ============================================================

def section(title: str) -> str:
    return f"\n{'=' * 80}\n{title}\n{'=' * 80}\n"


def normalize_path(value: str) -> str:
    value = value.strip()

    value = value.replace("\\", "/")

    # Remove line-number suffix when possible:
    # backend/foo.py:123
    value = re.sub(r":\d+$", "", value)

    return value


def extract_paths(text: str) -> List[str]:
    """
    Extract likely Python repository paths from arbitrary forensic output.
    """

    results = []

    pattern = re.compile(
        r"""
        (?:
            [A-Za-z]:[\\/]
        )?
        [A-Za-z0-9_.\-/\\]+
        \.py
        (?:[:]\d+)?
        """,
        re.VERBOSE,
    )

    for match in pattern.findall(text):
        path = normalize_path(match)

        if path not in results:
            results.append(path)

    return results


def unique(items: Iterable[str]) -> List[str]:
    seen = set()
    result = []

    for item in items:
        if item not in seen:
            seen.add(item)
            result.append(item)

    return result


def get_section(
    text: str,
    start_title: str,
    next_title: Optional[str] = None,
) -> str:
    """
    Extract a report section based on its title.
    """

    start_marker = "=" * 80 + "\n" + start_title

    start = text.find(start_marker)

    if start == -1:
        # fallback: locate title directly
        start = text.find(start_title)

    if start == -1:
        return ""

    if next_title:
        next_marker = "=" * 80 + "\n" + next_title

        end = text.find(next_marker, start + len(start_title))

        if end == -1:
            end = len(text)

        return text[start:end]

    return text[start:]


def lines_matching(
    text: str,
    patterns: Iterable[str],
) -> List[str]:

    compiled = [
        re.compile(pattern, re.IGNORECASE)
        for pattern in patterns
    ]

    results = []

    for line in text.splitlines():
        stripped = line.strip()

        if not stripped:
            continue

        if any(pattern.search(stripped) for pattern in compiled):
            results.append(stripped)

    return unique(results)


def find_context(
    text: str,
    pattern: str,
    before: int = 4,
    after: int = 8,
) -> List[str]:

    regex = re.compile(pattern, re.IGNORECASE)

    lines = text.splitlines()

    locations = []

    for index, line in enumerate(lines):
        if regex.search(line):
            start = max(0, index - before)
            end = min(len(lines), index + after + 1)

            block = lines[start:end]

            locations.append(
                "\n".join(block)
            )

    return locations


# ============================================================
# Evidence extraction
# ============================================================

def extract_class_definitions(text: str) -> Dict[str, List[str]]:
    result = defaultdict(list)

    pattern = re.compile(
        r"^(.*?):(\d+)\s+bases=.*$"
    )

    for line in text.splitlines():
        match = pattern.match(line.strip())

        if not match:
            continue

        location = match.group(1)
        line_no = match.group(2)

        # Find class name from preceding text.
        for class_name in [
            "EVEngine",
            "EVRepository",
            "SignalManager",
            "SignalRuntime",
            "CapitalEngine",
            "RiskEngine",
            "DecisionTrace",
        ]:
            if class_name in line:
                result[class_name].append(
                    f"{normalize_path(location)}:{line_no}"
                )

    return result


def extract_constructor_lines(text: str) -> Dict[str, List[str]]:
    result = defaultdict(list)

    pattern = re.compile(
        r"^(.*?):(\d+)\s+"
        r"(EVEngine|EVRepository|SignalManager|SignalRuntime|"
        r"CapitalEngine|RiskEngine)\.__init__\((.*?)\)"
    )

    for line in text.splitlines():
        match = pattern.match(line.strip())

        if not match:
            continue

        location = normalize_path(match.group(1))
        line_no = match.group(2)
        class_name = match.group(3)
        args = match.group(4)

        result[class_name].append(
            f"{location}:{line_no}  "
            f"{class_name}.__init__({args})"
        )

    return result


def extract_instantiations(
    text: str,
    keyword: str,
) -> List[str]:

    results = []

    patterns = [
        rf"^(.+?):(\d+)\s+.*\b{re.escape(keyword)}\b.*$",
        rf".*\b{re.escape(keyword)}\s*\(.*",
    ]

    for line in text.splitlines():

        stripped = line.strip()

        if not stripped:
            continue

        for pattern in patterns:
            if re.search(pattern, stripped):
                results.append(stripped)
                break

    return unique(results)


def extract_compute_ev(text: str) -> List[str]:

    results = []

    for line in text.splitlines():

        if "compute_ev" not in line:
            continue

        stripped = line.strip()

        if stripped:
            results.append(stripped)

    return unique(results)


def extract_identity_evidence(text: str) -> List[str]:

    patterns = [
        r"decision_artifact_id",
        r"decision_trace_id",
        r"DecisionTrace",
        r"trace_id",
        r"candidate_id",
        r"opportunity_id",
        r"lifecycle_trace_id",
        r"uuid\.uuid4",
        r"time\.time",
        r"average_price",
        r"entry_price",
    ]

    return lines_matching(text, patterns)


# ============================================================
# Classification
# ============================================================

def classify_ev_engine(
    constructors: Dict[str, List[str]],
    instantiations: List[str],
) -> Tuple[str, List[str]]:

    evidence = []

    count = len(instantiations)

    if count == 0:
        return (
            "NOT VERIFIED",
            ["No EVEngine instantiation was found in the forensic report."],
        )

    if count == 1:
        evidence.append(
            "Exactly one EVEngine instantiation was found."
        )
    else:
        evidence.append(
            f"{count} EVEngine instantiation/reference lines were found. "
            "Multiple instances must be manually verified."
        )

    if constructors.get("EVEngine"):
        evidence.extend(
            constructors["EVEngine"]
        )

    if any(
        "SignalManager" in line
        for line in instantiations
    ):
        return (
            "BLOCKER — EVEngine appears to be created in/near SignalManager",
            evidence,
        )

    return (
        "CANDIDATE CANONICAL EVENGINE",
        evidence,
    )


def classify_repository(
    instantiations: List[str],
) -> Tuple[str, List[str]]:

    if not instantiations:
        return (
            "NOT VERIFIED",
            ["No EVRepository instantiation was found."],
        )

    if len(instantiations) == 1:
        return (
            "CANDIDATE CANONICAL EVREPOSITORY",
            [
                "Exactly one EVRepository instantiation/reference "
                "was found."
            ],
        )

    return (
        "REVIEW REQUIRED",
        [
            f"{len(instantiations)} EVRepository instantiation/reference "
            "lines were found."
        ],
    )


def identify_protected_files(paths: Iterable[str]) -> List[str]:

    protected_terms = [
        "capital_engine.py",
        "risk_engine.py",
        "decision_trace.py",
        "learning_manager.py",
        "adaptive_learning",
        "pattern",
        "portfolio",
        "frontend",
    ]

    result = []

    for path in paths:
        normalized = path.lower()

        if any(
            term in normalized
            for term in protected_terms
        ):
            result.append(path)

    return unique(result)


def identify_high_priority_files(
    paths: Iterable[str],
) -> List[str]:

    priority_terms = [
        "signal_manager.py",
        "signal_runtime.py",
        "ev_engine.py",
        "bootstrap.py",
        "container.py",
        "service_registry.py",
        "services.py",
        "application.py",
        "main.py",
        "runtime.py",
    ]

    result = []

    for path in paths:
        normalized = path.lower()

        if any(
            term in normalized
            for term in priority_terms
        ):
            result.append(path)

    return unique(result)


# ============================================================
# Main analysis
# ============================================================

def main() -> int:

    report_path = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else DEFAULT_REPORT
    )

    output_path = (
        Path(sys.argv[2])
        if len(sys.argv) > 2
        else DEFAULT_OUTPUT
    )

    if not report_path.exists():
        print(
            "ERROR: forensic report not found:"
        )
        print(
            f"    {report_path.resolve()}"
        )
        print()
        print(
            "Run the repository forensic scanner first."
        )
        return 1

    text = report_path.read_text(
        encoding="utf-8",
        errors="replace",
    )

    generated = datetime.now().isoformat(
        timespec="seconds"
    )

    output: List[str] = []

    def write(value: str = "") -> None:
        output.append(value)

    # ========================================================
    # Header
    # ========================================================

    write("=" * 80)
    write("PHASE 2C B5 — CANONICAL EVENGINE WIRING ANALYSIS")
    write("=" * 80)
    write()
    write(f"Source report:")
    write(f"    {report_path.resolve()}")
    write()
    write(f"Generated:")
    write(f"    {generated}")
    write()
    write("MODE:")
    write("    READ-ONLY ANALYSIS")
    write()
    write("PRODUCTION FILES MODIFIED:")
    write("    NONE")
    write()

    # ========================================================
    # 1. Basic report sanity
    # ========================================================

    write(section("1. FORENSIC REPORT SANITY"))

    if "EVENGINE INSTANTIATIONS" in text:
        write("EVEngine instantiation section: PRESENT")
    else:
        write("EVEngine instantiation section: MISSING")

    if "EVREPOSITORY INSTANTIATIONS" in text:
        write("EVRepository instantiation section: PRESENT")
    else:
        write("EVRepository instantiation section: MISSING")

    if "SIGNALMANAGER INSTANTIATIONS" in text:
        write("SignalManager instantiation section: PRESENT")
    else:
        write("SignalManager instantiation section: MISSING")

    if "SIGNALRUNTIME INSTANTIATIONS" in text:
        write("SignalRuntime instantiation section: PRESENT")
    else:
        write("SignalRuntime instantiation section: MISSING")

    # ========================================================
    # 2. Class definitions
    # ========================================================

    class_defs = extract_class_definitions(text)

    write(section("2. EXACT CLASS DEFINITIONS"))

    for class_name in [
        "EVRepository",
        "EVEngine",
        "DecisionTrace",
        "SignalManager",
        "SignalRuntime",
        "CapitalEngine",
        "RiskEngine",
    ]:

        matches = class_defs.get(class_name, [])

        write()
        write(class_name + ":")

        if not matches:
            write("    NOT FOUND IN REPORT")
        else:
            for item in matches:
                write(f"    {item}")

    # ========================================================
    # 3. Constructor signatures
    # ========================================================

    constructors = extract_constructor_lines(text)

    write(section("3. EXACT CONSTRUCTOR SIGNATURES"))

    for class_name in [
        "EVRepository",
        "EVEngine",
        "SignalManager",
        "SignalRuntime",
        "CapitalEngine",
        "RiskEngine",
    ]:

        write()
        write(class_name + ":")

        matches = constructors.get(class_name, [])

        if not matches:
            write("    NOT FOUND")
        else:
            for item in matches:
                write(f"    {item}")

    # ========================================================
    # 4. EVEngine instantiation
    # ========================================================

    ev_engine_instantiations = extract_instantiations(
        text,
        "EVEngine",
    )

    write(section("4. EVENGINE INSTANTIATION ANALYSIS"))

    write(
        f"Total EVEngine-related instantiation/reference lines: "
        f"{len(ev_engine_instantiations)}"
    )

    for item in ev_engine_instantiations:
        write(f"    {item}")

    ev_status, ev_evidence = classify_ev_engine(
        constructors,
        ev_engine_instantiations,
    )

    write()
    write("CLASSIFICATION:")
    write(f"    {ev_status}")

    for item in ev_evidence:
        write(f"    - {item}")

    # ========================================================
    # 5. EVRepository instantiation
    # ========================================================

    repo_instantiations = extract_instantiations(
        text,
        "EVRepository",
    )

    write(section("5. EVREPOSITORY INSTANTIATION ANALYSIS"))

    write(
        f"Total EVRepository-related lines: "
        f"{len(repo_instantiations)}"
    )

    for item in repo_instantiations:
        write(f"    {item}")

    repo_status, repo_evidence = classify_repository(
        repo_instantiations
    )

    write()
    write("CLASSIFICATION:")
    write(f"    {repo_status}")

    for item in repo_evidence:
        write(f"    - {item}")

    # ========================================================
    # 6. SignalManager
    # ========================================================

    signal_manager_instantiations = extract_instantiations(
        text,
        "SignalManager",
    )

    write(section("6. SIGNALMANAGER CONSTRUCTION"))

    if not signal_manager_instantiations:
        write("SignalManager instantiation: NOT FOUND")
    else:
        for item in signal_manager_instantiations:
            write(item)

    # ========================================================
    # 7. SignalRuntime
    # ========================================================

    signal_runtime_instantiations = extract_instantiations(
        text,
        "SignalRuntime",
    )

    write(section("7. SIGNALRUNTIME CONSTRUCTION"))

    if not signal_runtime_instantiations:
        write("SignalRuntime instantiation: NOT FOUND")
    else:
        for item in signal_runtime_instantiations:
            write(item)

    # ========================================================
    # 8. compute_ev
    # ========================================================

    compute_calls = extract_compute_ev(text)

    write(section("8. compute_ev() CALL SITES"))

    if not compute_calls:
        write("No compute_ev call lines found.")
    else:
        for item in compute_calls:
            write(item)

    # ========================================================
    # 9. Identity evidence
    # ========================================================

    identity_evidence = extract_identity_evidence(text)

    write(section("9. IDENTITY EVIDENCE"))

    for item in identity_evidence:
        write(item)

    # ========================================================
    # 10. Critical identity questions
    # ========================================================

    write(section("10. CRITICAL IDENTITY QUESTIONS"))

    identity_questions = [
        (
            "decision_artifact_id exists",
            r"\bdecision_artifact_id\b",
        ),
        (
            "DecisionTrace.trace_id exists",
            r"DecisionTrace\.trace_id",
        ),
        (
            "uuid.uuid4() exists",
            r"uuid\.uuid4",
        ),
        (
            "candidate_id exists",
            r"\bcandidate_id\b",
        ),
        (
            "opportunity_id exists",
            r"\bopportunity_id\b",
        ),
        (
            "lifecycle_trace_id exists",
            r"\blifecycle_trace_id\b",
        ),
        (
            "timestamp identity generation exists",
            r"time\.time",
        ),
    ]

    for label, pattern in identity_questions:

        found = bool(
            re.search(
                pattern,
                text,
                re.IGNORECASE,
            )
        )

        write(
            f"{label}: "
            f"{'YES' if found else 'NO'}"
        )

    # ========================================================
    # 11. Entry contract evidence
    # ========================================================

    write(section("11. ENTRY_PRICE CONTRACT EVIDENCE"))

    entry_lines = lines_matching(
        text,
        [
            r"\bentry_price\b",
            r"\bentry\b",
        ],
    )

    if not entry_lines:
        write(
            "No entry_price evidence found in forensic report."
        )
    else:
        for line in entry_lines[:100]:
            write(line)

    # ========================================================
    # 12. Dependency injection evidence
    # ========================================================

    write(section("12. DEPENDENCY-INJECTION EVIDENCE"))

    di_lines = lines_matching(
        text,
        [
            r"dependency",
            r"inject",
            r"container",
            r"service registry",
            r"bootstrap",
            r"registration",
            r"provider",
            r"context",
            r"factory",
        ],
    )

    if not di_lines:
        write(
            "No explicit DI evidence found in forensic output."
        )
    else:
        for line in di_lines[:200]:
            write(line)

    # ========================================================
    # 13. Candidate files
    # ========================================================

    all_paths = extract_paths(text)

    high_priority = identify_high_priority_files(
        all_paths
    )

    protected = identify_protected_files(
        all_paths
    )

    write(section("13. HIGH-PRIORITY FILES FOR MANUAL REVIEW"))

    if not high_priority:
        write("NONE AUTOMATICALLY IDENTIFIED")
    else:
        for path in high_priority:
            write(f"    {path}")

    write(section("14. PROTECTED / DO-NOT-TOUCH FILES FOUND"))

    if not protected:
        write("NONE IDENTIFIED FROM PATHS")
    else:
        for path in protected:
            write(f"    {path}")

    # ========================================================
    # 15. Exact files we need to inspect
    # ========================================================

    write(section("15. EXACT FILES REQUIRED FOR NEXT DECISION"))

    required_file_patterns = [
        "ev_engine.py",
        "ev_repository.py",
        "signal_manager.py",
        "signal_runtime.py",
        "bootstrap.py",
        "container.py",
        "service_registry.py",
        "services.py",
        "application.py",
        "main.py",
        "runtime.py",
    ]

    required = []

    for path in all_paths:

        lower = path.lower()

        if any(
            pattern in lower
            for pattern in required_file_patterns
        ):
            required.append(path)

    required = unique(required)

    if not required:
        write(
            "No obvious required files identified automatically."
        )
    else:
        for path in required:
            write(f"    {path}")

    # ========================================================
    # 16. Contradiction detection
    # ========================================================

    write(section("16. CONTRADICTION / SAFETY ANALYSIS"))

    contradictions = []

    if len(ev_engine_instantiations) > 1:
        contradictions.append(
            "Multiple EVEngine instantiation/reference lines detected. "
            "Canonical instance must be manually established."
        )

    if len(repo_instantiations) > 1:
        contradictions.append(
            "Multiple EVRepository instantiation/reference lines detected. "
            "Canonical repository must be manually established."
        )

    if any(
        "SignalManager" in item
        for item in ev_engine_instantiations
    ):
        contradictions.append(
            "EVEngine appears to be instantiated from SignalManager "
            "context. This must not happen unless proven canonical."
        )

    if any(
        "SignalManager" in item
        for item in repo_instantiations
    ):
        contradictions.append(
            "EVRepository appears to be instantiated from SignalManager "
            "context. This is prohibited."
        )

    if not constructors.get("EVEngine"):
        contradictions.append(
            "EVEngine constructor signature could not be extracted."
        )

    if not constructors.get("SignalManager"):
        contradictions.append(
            "SignalManager constructor signature could not be extracted."
        )

    if not signal_manager_instantiations:
        contradictions.append(
            "SignalManager construction could not be located."
        )

    if not signal_runtime_instantiations:
        contradictions.append(
            "SignalRuntime construction could not be located."
        )

    if not compute_calls:
        contradictions.append(
            "No compute_ev() call site was found in the report."
        )

    if contradictions:
        for item in contradictions:
            write(f"BLOCKER / REVIEW: {item}")
    else:
        write(
            "No automatic contradiction was detected by this analyzer."
        )
        write(
            "Manual source inspection is still required."
        )

    # ========================================================
    # 17. Proposed minimal modification set
    # ========================================================

    write(section("17. PRELIMINARY MINIMAL MODIFICATION SET"))

    write(
        "IMPORTANT: This is NOT an approval to modify these files."
    )
    write(
        "It is a shortlist derived from the forensic report."
    )
    write()

    if any(
        "signal_manager.py" in path.lower()
        for path in all_paths
    ):
        write(
            "1. SignalManager file:"
        )

        for path in all_paths:
            if "signal_manager.py" in path.lower():
                write(f"       {path}")

    else:
        write(
            "1. SignalManager file: NOT LOCATED"
        )

    if any(
        "signal_runtime" in path.lower()
        for path in all_paths
    ):
        write(
            "2. SignalRuntime file:"
        )

        for path in all_paths:
            if "signal_runtime" in path.lower():
                write(f"       {path}")

    else:
        write(
            "2. SignalRuntime file: NOT LOCATED"
        )

    if any(
        "ev_engine.py" in path.lower()
        for path in all_paths
    ):
        write(
            "3. EVEngine file:"
        )

        for path in all_paths:
            if "ev_engine.py" in path.lower():
                write(f"       {path}")

    else:
        write(
            "3. EVEngine file: NOT LOCATED"
        )

    write(
        "4. Bootstrap/container:"
    )

    bootstrap_paths = [
        path
        for path in all_paths
        if any(
            token in path.lower()
            for token in [
                "bootstrap.py",
                "container.py",
                "service_registry.py",
                "services.py",
                "application.py",
                "main.py",
            ]
        )
    ]

    if bootstrap_paths:
        for path in unique(bootstrap_paths):
            write(f"       {path}")
    else:
        write(
            "       NOT AUTOMATICALLY LOCATED"
        )

    write()
    write(
        "EVRepository:"
    )

    repo_paths = [
        path
        for path in all_paths
        if "ev_repository.py" in path.lower()
    ]

    if repo_paths:
        for path in repo_paths:
            write(
                f"       {path} — VERIFY ONLY / EXPECTED UNMODIFIED"
            )
    else:
        write(
            "       NOT LOCATED"
        )

    # ========================================================
    # 18. Files explicitly expected to remain unchanged
    # ========================================================

    write(section("18. FILES EXPECTED TO REMAIN UNCHANGED"))

    protected_expected = [
        "CapitalEngine",
        "RiskEngine",
        "DecisionTrace implementation",
        "Execution identity generation",
        "Prediction/Outcome/Learning",
        "EVRepository unless forensic evidence contradicts it",
    ]

    for item in protected_expected:
        write(f"    {item}")

    # ========================================================
    # 19. Manual source inspection checklist
    # ========================================================

    write(section("19. MANUAL SOURCE INSPECTION CHECKLIST"))

    checklist = [
        "Open the exact EVRepository constructor.",
        "Open the exact EVEngine constructor.",
        "Open EVEngine.compute_ev() completely.",
        "Locate DecisionTrace construction inside EVEngine.",
        "Confirm the exact current trace_id assignment.",
        "Confirm whether compute_ev() accepts opportunity_id/candidate_id.",
        "Confirm whether compute_ev() accepts an explicit artifact ID.",
        "Open SignalManager.__init__().",
        "Open SignalManager.handle_probability().",
        "Locate the exact SignalManager(...) construction call.",
        "Open SignalRuntime.__init__().",
        "Locate the exact SignalRuntime(...) construction call.",
        "Locate the application bootstrap/container.",
        "Trace EVRepository → EVEngine.",
        "Trace EVEngine → SignalRuntime.",
        "Trace SignalRuntime → SignalManager.",
        "Confirm there is only one canonical live EVEngine.",
        "Confirm SignalManager does not instantiate EVEngine.",
        "Confirm SignalManager does not instantiate EVRepository.",
        "Confirm no second EVRepository is created for the B5 path.",
        "Confirm existing non-B5 EVEngine callers.",
        "Confirm existing CapitalEngine wiring remains independent.",
        "Confirm existing RiskEngine wiring remains independent.",
    ]

    for index, item in enumerate(
        checklist,
        start=1,
    ):
        write(f"{index:02d}. [ ] {item}")

    # ========================================================
    # 20. What we need next
    # ========================================================

    write(section("20. WHAT TO PROVIDE FOR THE NEXT STEP"))

    write(
        "The forensic TXT report alone may be insufficient if the "
        "scanner only captured signatures and references."
    )
    write()
    write(
        "The next implementation decision requires the COMPLETE source "
        "content of only the files identified in sections 15 and 17."
    )
    write()
    write(
        "Do NOT provide the entire repository."
    )
    write()
    write(
        "The target evidence is:"
    )
    write(
        "    EVRepository complete file"
    )
    write(
        "    EVEngine complete file"
    )
    write(
        "    SignalManager complete file"
    )
    write(
        "    SignalRuntime complete file"
    )
    write(
        "    exact bootstrap/container file"
    )
    write(
        "    exact file that constructs SignalManager"
    )
    write(
        "    exact file that constructs EVEngine"
    )
    write()
    write(
        "If two roles occur in the same file, provide that file only once."
    )

    # ========================================================
    # 21. Final gate
    # ========================================================

    write(section("21. B5 IMPLEMENTATION GATE"))

    write("ENTRY SEMANTIC:")
    write("    D — STRATEGY-DEFINED ENTRY PRICE")
    write()

    write("LIVE PRODUCTION STRATEGY CALLER:")
    write("    NONE")
    write()

    write("ENTRY FORMULA:")
    write("    NOT PRESENT")
    write()

    write("ENTRY FALLBACK:")
    write("    FORBIDDEN")
    write()

    write("CANONICAL EVENGINE:")
    write(
        f"    {ev_status}"
    )
    write()

    write("CANONICAL EVREPOSITORY:")
    write(
        f"    {repo_status}"
    )
    write()

    write("DECISIONTRACE PRODUCER:")
    write("    EVEngine ONLY")
    write()

    write("DECISIONTRACE SELECTOR:")
    write("    DecisionTrace.trace_id ONLY")
    write()

    write("LIFECYCLE TRACE:")
    write("    CORRELATION / INDEX ONLY")
    write()

    write("CAPITALENGINE:")
    write("    UNCHANGED")
    write()

    write("RISKENGINE:")
    write("    UNCHANGED")
    write()

    write("LEARNING RECONSTRUCTION:")
    write("    FORBIDDEN")
    write()

    write("PRODUCTION FILES MODIFIED:")
    write("    NONE")
    write()

    write("CURRENT B5 STATUS:")
    write("    ANALYSIS COMPLETE — IMPLEMENTATION NOT YET AUTHORIZED")
    write()

    write("NEXT GATE:")
    write(
        "    Inspect the exact source files identified above before "
        "producing copy-paste replacement files."
    )

    # ========================================================
    # Write output
    # ========================================================

    final_text = "\n".join(output)

    output_path.write_text(
        final_text,
        encoding="utf-8",
    )

    print()
    print("=" * 70)
    print("PHASE 2C B5 ANALYSIS COMPLETE")
    print("=" * 70)
    print()
    print(f"Input:")
    print(f"    {report_path.resolve()}")
    print()
    print(f"Output:")
    print(f"    {output_path.resolve()}")
    print()
    print(f"Output size:")
    print(f"    {output_path.stat().st_size:,} bytes")
    print()
    print("Production repository files were NOT modified.")
    print()
    print(
        "Next: review PHASE2C_B5_EV_WIRING_ANALYSIS.txt "
        "and provide the identified source files."
    )
    print("=" * 70)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())