#!/usr/bin/env python3
"""
PHASE 2C B5
Canonical EVEngine Wiring - Read-Only Repository Forensic Scanner

PURPOSE
-------
Identify the exact production files that may need modification for:

    canonical EVRepository
        ↓
    canonical EVEngine
        ↓
    SignalManager
        ↓
    future explicit entry_price
        ↓
    DecisionTrace

This script DOES NOT:
    - modify files
    - create files
    - rewrite code
    - create entry_price
    - create EVEngine
    - create EVRepository
    - run tests
    - import application modules
    - execute application code

It performs static repository inspection only.

RUN FROM:
    repository root

EXAMPLE:
    python tools/b5_find_ev_wiring_files.py

OPTIONAL:
    python tools/b5_find_ev_wiring_files.py C:\\path\\to\\repo
"""

from __future__ import annotations

import ast
import os
import re
import sys
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, List, Optional, Tuple


# ============================================================
# Configuration
# ============================================================

DEFAULT_ROOT = Path.cwd()

EXCLUDED_DIRS = {
    ".git",
    ".github",
    ".idea",
    ".vscode",
    "__pycache__",
    ".pytest_cache",
    ".mypy_cache",
    ".ruff_cache",
    ".tox",
    "venv",
    ".venv",
    "env",
    ".env",
    "node_modules",
    "dist",
    "build",
    "coverage",
}

INCLUDE_SUFFIXES = {
    ".py",
}

TARGET_NAMES = {
    "EVEngine",
    "EVRepository",
    "SignalManager",
    "SignalRuntime",
    "DecisionTrace",
    "CapitalEngine",
    "RiskEngine",
}

TARGET_METHODS = {
    "compute_ev",
    "get_decision_trace",
    "handle_probability",
    "handle_candidate",
    "generate_signal",
    "generate_signal",
    "score_candidate",
}

IDENTITY_TERMS = {
    "trace_id",
    "decision_trace_id",
    "decision_artifact_id",
    "candidate_id",
    "opportunity_id",
    "lifecycle_trace_id",
    "execution_identity",
    "prediction_id",
    "average_price",
    "entry_price",
    "ltp",
}

EVENT_TERMS = {
    "PROBABILITY_UPDATED_EVENT",
    "SIGNAL_GENERATED_EVENT",
    "RISK_APPROVED_EVENT",
    "POSITION_OPENED_EVENT",
    "FEATURE_VECTOR_UPDATED_EVENT",
    "SCANNER_CANDIDATE_EVENT",
}


# ============================================================
# Data structures
# ============================================================

@dataclass
class Finding:
    path: Path
    line: int
    category: str
    text: str


@dataclass
class ClassInfo:
    path: Path
    line: int
    name: str
    bases: List[str]


@dataclass
class FunctionInfo:
    path: Path
    line: int
    class_name: Optional[str]
    name: str
    args: List[str]


@dataclass
class CallInfo:
    path: Path
    line: int
    caller_class: Optional[str]
    caller_function: Optional[str]
    expression: str


# ============================================================
# Utility
# ============================================================

def print_header(title: str) -> None:
    print()
    print("=" * 80)
    print(title)
    print("=" * 80)


def relative(path: Path, root: Path) -> str:
    try:
        return str(path.relative_to(root))
    except ValueError:
        return str(path)


def safe_read(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        try:
            return path.read_text(encoding="utf-8-sig")
        except Exception:
            return ""
    except Exception:
        return ""


def iter_python_files(root: Path) -> Iterable[Path]:
    for current_root, dirs, files in os.walk(root):
        dirs[:] = [
            d for d in dirs
            if d not in EXCLUDED_DIRS
        ]

        for filename in files:
            path = Path(current_root) / filename

            if path.suffix.lower() not in INCLUDE_SUFFIXES:
                continue

            yield path


def node_line(node: ast.AST) -> int:
    return getattr(node, "lineno", 0)


def dotted_name(node: ast.AST) -> str:
    if isinstance(node, ast.Name):
        return node.id

    if isinstance(node, ast.Attribute):
        left = dotted_name(node.value)
        if left:
            return f"{left}.{node.attr}"
        return node.attr

    return ""


def function_args(node: ast.FunctionDef | ast.AsyncFunctionDef) -> List[str]:
    args = []

    for arg in node.args.posonlyargs:
        args.append(arg.arg)

    for arg in node.args.args:
        args.append(arg.arg)

    if node.args.vararg:
        args.append("*" + node.args.vararg.arg)

    for arg in node.args.kwonlyargs:
        args.append(arg.arg)

    if node.args.kwarg:
        args.append("**" + node.args.kwarg.arg)

    return args


# ============================================================
# AST inspection
# ============================================================

class RepositoryScanner(ast.NodeVisitor):
    def __init__(self, path: Path, root: Path):
        self.path = path
        self.root = root

        self.classes: List[ClassInfo] = []
        self.functions: List[FunctionInfo] = []
        self.calls: List[CallInfo] = []
        self.findings: List[Finding] = []

        self.current_class: Optional[str] = None
        self.current_function: Optional[str] = None

    def visit_ClassDef(self, node: ast.ClassDef) -> None:
        bases = []

        for base in node.bases:
            name = dotted_name(base)
            if name:
                bases.append(name)

        self.classes.append(
            ClassInfo(
                path=self.path,
                line=node.lineno,
                name=node.name,
                bases=bases,
            )
        )

        previous_class = self.current_class
        self.current_class = node.name

        if node.name in TARGET_NAMES:
            self.findings.append(
                Finding(
                    self.path,
                    node.lineno,
                    "TARGET_CLASS",
                    f"class {node.name}",
                )
            )

        self.generic_visit(node)

        self.current_class = previous_class

    def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
        args = function_args(node)

        self.functions.append(
            FunctionInfo(
                path=self.path,
                line=node.lineno,
                class_name=self.current_class,
                name=node.name,
                args=args,
            )
        )

        if node.name in TARGET_METHODS:
            self.findings.append(
                Finding(
                    self.path,
                    node.lineno,
                    "TARGET_METHOD",
                    f"{self.current_class + '.' if self.current_class else ''}{node.name}({', '.join(args)})",
                )
            )

        previous_function = self.current_function
        self.current_function = node.name

        self.generic_visit(node)

        self.current_function = previous_function

    visit_AsyncFunctionDef = visit_FunctionDef

    def visit_Call(self, node: ast.Call) -> None:
        expression = dotted_name(node.func)

        if expression:
            self.calls.append(
                CallInfo(
                    path=self.path,
                    line=node.lineno,
                    caller_class=self.current_class,
                    caller_function=self.current_function,
                    expression=expression,
                )
            )

        # EVEngine(...)
        if expression.endswith("EVEngine"):
            self.findings.append(
                Finding(
                    self.path,
                    node.lineno,
                    "EVENGINE_INSTANTIATION",
                    expression,
                )
            )

        # EVRepository(...)
        if expression.endswith("EVRepository"):
            self.findings.append(
                Finding(
                    self.path,
                    node.lineno,
                    "EVREPOSITORY_INSTANTIATION",
                    expression,
                )
            )

        # SignalManager(...)
        if expression.endswith("SignalManager"):
            self.findings.append(
                Finding(
                    self.path,
                    node.lineno,
                    "SIGNALMANAGER_INSTANTIATION",
                    expression,
                )
            )

        # SignalRuntime(...)
        if expression.endswith("SignalRuntime"):
            self.findings.append(
                Finding(
                    self.path,
                    node.lineno,
                    "SIGNALRUNTIME_INSTANTIATION",
                    expression,
                )
            )

        # EVEngine.compute_ev(...)
        if expression.endswith("compute_ev"):
            self.findings.append(
                Finding(
                    self.path,
                    node.lineno,
                    "COMPUTE_EV_CALL",
                    expression,
                )
            )

        # get_decision_trace(...)
        if expression.endswith("get_decision_trace"):
            self.findings.append(
                Finding(
                    self.path,
                    node.lineno,
                    "EXACT_DECISIONTRACE_LOOKUP",
                    expression,
                )
            )

        self.generic_visit(node)


# ============================================================
# AST scan
# ============================================================

def parse_python(path: Path, root: Path) -> Optional[RepositoryScanner]:
    source = safe_read(path)

    if not source:
        return None

    try:
        tree = ast.parse(source, filename=str(path))
    except SyntaxError as exc:
        print(
            f"[WARN] Syntax error while parsing "
            f"{relative(path, root)}:{exc.lineno}: {exc.msg}"
        )
        return None
    except Exception as exc:
        print(
            f"[WARN] Could not parse "
            f"{relative(path, root)}: {exc}"
        )
        return None

    scanner = RepositoryScanner(path, root)
    scanner.visit(tree)

    return scanner


# ============================================================
# Text-level inspection
# ============================================================

def text_findings(path: Path, root: Path) -> List[Finding]:
    source = safe_read(path)

    if not source:
        return []

    results = []

    patterns = {
        "ENTRY_PRICE_REFERENCE": r"\bentry_price\b",
        "DECISION_ARTIFACT_ID": r"\bdecision_artifact_id\b",
        "DECISION_TRACE_ID": r"\bdecision_trace_id\b",
        "TRACE_ID": r"\btrace_id\b",
        "LIFECYCLE_TRACE_ID": r"\blifecycle_trace_id\b",
        "CANDIDATE_ID": r"\bcandidate_id\b",
        "OPPORTUNITY_ID": r"\bopportunity_id\b",
        "AVERAGE_PRICE": r"\baverage_price\b",
        "LTP": r"\bltp\b",
        "PROBABILITY_UPDATED_EVENT": r"PROBABILITY_UPDATED_EVENT",
        "SIGNAL_GENERATED_EVENT": r"SIGNAL_GENERATED_EVENT",
        "RISK_APPROVED_EVENT": r"RISK_APPROVED_EVENT",
        "POSITION_OPENED_EVENT": r"POSITION_OPENED_EVENT",
        "UUID4": r"\buuid\.uuid4\s*\(",
        "TIME_MILLISECONDS": r"time\.time\s*\(",
    }

    lines = source.splitlines()

    for number, line in enumerate(lines, start=1):
        for category, pattern in patterns.items():
            if re.search(pattern, line):
                results.append(
                    Finding(
                        path,
                        number,
                        category,
                        line.strip(),
                    )
                )

    return results


# ============================================================
# Source extraction helpers
# ============================================================

def find_class(scanner: RepositoryScanner, name: str) -> List[ClassInfo]:
    return [
        item
        for item in scanner.classes
        if item.name == name
    ]


def find_function(
    scanner: RepositoryScanner,
    name: str,
) -> List[FunctionInfo]:
    return [
        item
        for item in scanner.functions
        if item.name == name
    ]


# ============================================================
# Main report
# ============================================================

def main() -> int:
    if len(sys.argv) > 1:
        root = Path(sys.argv[1]).resolve()
    else:
        root = DEFAULT_ROOT.resolve()

    if not root.exists():
        print(f"[ERROR] Repository path does not exist: {root}")
        return 1

    if not root.is_dir():
        print(f"[ERROR] Repository path is not a directory: {root}")
        return 1

    print()
    print("PHASE 2C B5 — CANONICAL EVENGINE WIRING FORENSIC")
    print(f"Repository root: {root}")
    print("MODE: READ-ONLY")
    print("NO FILES WILL BE MODIFIED")

    python_files = list(iter_python_files(root))

    print()
    print(f"Python files scanned: {len(python_files)}")

    scanners: List[RepositoryScanner] = []
    all_ast_findings: List[Finding] = []
    all_text_findings: List[Finding] = []

    for path in python_files:
        scanner = parse_python(path, root)

        if scanner:
            scanners.append(scanner)
            all_ast_findings.extend(scanner.findings)

        all_text_findings.extend(
            text_findings(path, root)
        )

    # --------------------------------------------------------
    # 1. Target classes
    # --------------------------------------------------------

    print_header("1. TARGET CLASS DEFINITIONS")

    target_class_found = defaultdict(list)

    for scanner in scanners:
        for cls in scanner.classes:
            if cls.name in TARGET_NAMES:
                target_class_found[cls.name].append(cls)

    for name in sorted(TARGET_NAMES):
        matches = target_class_found.get(name, [])

        if not matches:
            print(f"{name}: NOT FOUND")
            continue

        for match in matches:
            print(
                f"{name}: "
                f"{relative(match.path, root)}:{match.line}"
                f"  bases={match.bases}"
            )

    # --------------------------------------------------------
    # 2. Target methods
    # --------------------------------------------------------

    print_header("2. TARGET METHOD DEFINITIONS")

    for scanner in scanners:
        for function in scanner.functions:
            if function.name in TARGET_METHODS:
                owner = (
                    f"{function.class_name}.{function.name}"
                    if function.class_name
                    else function.name
                )

                print(
                    f"{relative(function.path, root)}:"
                    f"{function.line}  "
                    f"{owner}("
                    f"{', '.join(function.args)}"
                    f")"
                )

    # --------------------------------------------------------
    # 3. EVEngine instantiations
    # --------------------------------------------------------

    print_header("3. EVENGINE INSTANTIATIONS")

    ev_instantiations = [
        finding
        for finding in all_ast_findings
        if finding.category == "EVENGINE_INSTANTIATION"
    ]

    if not ev_instantiations:
        print("NONE FOUND")
    else:
        for finding in ev_instantiations:
            print(
                f"{relative(finding.path, root)}:"
                f"{finding.line}  "
                f"{finding.text}"
            )

    # --------------------------------------------------------
    # 4. EVRepository instantiations
    # --------------------------------------------------------

    print_header("4. EVREPOSITORY INSTANTIATIONS")

    repo_instantiations = [
        finding
        for finding in all_ast_findings
        if finding.category == "EVREPOSITORY_INSTANTIATION"
    ]

    if not repo_instantiations:
        print("NONE FOUND")
    else:
        for finding in repo_instantiations:
            print(
                f"{relative(finding.path, root)}:"
                f"{finding.line}  "
                f"{finding.text}"
            )

    # --------------------------------------------------------
    # 5. SignalManager instantiations
    # --------------------------------------------------------

    print_header("5. SIGNALMANAGER INSTANTIATIONS")

    signal_manager_instantiations = [
        finding
        for finding in all_ast_findings
        if finding.category == "SIGNALMANAGER_INSTANTIATION"
    ]

    if not signal_manager_instantiations:
        print("NONE FOUND")
    else:
        for finding in signal_manager_instantiations:
            print(
                f"{relative(finding.path, root)}:"
                f"{finding.line}  "
                f"{finding.text}"
            )

    # --------------------------------------------------------
    # 6. SignalRuntime instantiations
    # --------------------------------------------------------

    print_header("6. SIGNALRUNTIME INSTANTIATIONS")

    runtime_instantiations = [
        finding
        for finding in all_ast_findings
        if finding.category == "SIGNALRUNTIME_INSTANTIATION"
    ]

    if not runtime_instantiations:
        print("NONE FOUND")
    else:
        for finding in runtime_instantiations:
            print(
                f"{relative(finding.path, root)}:"
                f"{finding.line}  "
                f"{finding.text}"
            )

    # --------------------------------------------------------
    # 7. compute_ev calls
    # --------------------------------------------------------

    print_header("7. compute_ev() CALL SITES")

    compute_calls = [
        finding
        for finding in all_ast_findings
        if finding.category == "COMPUTE_EV_CALL"
    ]

    if not compute_calls:
        print("NONE FOUND")
    else:
        for finding in compute_calls:
            print(
                f"{relative(finding.path, root)}:"
                f"{finding.line}  "
                f"{finding.text}"
            )

    # --------------------------------------------------------
    # 8. Exact DecisionTrace repository lookups
    # --------------------------------------------------------

    print_header("8. EXACT DecisionTrace LOOKUP CALLS")

    lookup_calls = [
        finding
        for finding in all_ast_findings
        if finding.category == "EXACT_DECISIONTRACE_LOOKUP"
    ]

    if not lookup_calls:
        print("NONE FOUND")
    else:
        for finding in lookup_calls:
            print(
                f"{relative(finding.path, root)}:"
                f"{finding.line}  "
                f"{finding.text}"
            )

    # --------------------------------------------------------
    # 9. Identity references
    # --------------------------------------------------------

    print_header("9. IDENTITY / ENTRY REFERENCES")

    identity_groups = defaultdict(list)

    for finding in all_text_findings:
        if finding.category in {
            "ENTRY_PRICE_REFERENCE",
            "DECISION_ARTIFACT_ID",
            "DECISION_TRACE_ID",
            "TRACE_ID",
            "LIFECYCLE_TRACE_ID",
            "CANDIDATE_ID",
            "OPPORTUNITY_ID",
            "AVERAGE_PRICE",
            "LTP",
            "UUID4",
            "TIME_MILLISECONDS",
        }:
            identity_groups[finding.category].append(finding)

    for category in sorted(identity_groups):
        print()
        print(f"[{category}]")

        # Avoid producing thousands of lines in huge repositories.
        findings = identity_groups[category]

        max_items = 100

        for finding in findings[:max_items]:
            print(
                f"  {relative(finding.path, root)}:"
                f"{finding.line}  "
                f"{finding.text}"
            )

        if len(findings) > max_items:
            print(
                f"  ... {len(findings) - max_items} additional "
                f"matches omitted"
            )

    # --------------------------------------------------------
    # 10. Event references
    # --------------------------------------------------------

    print_header("10. EVENT CONTRACT REFERENCES")

    event_groups = defaultdict(list)

    for finding in all_text_findings:
        if finding.category in {
            "PROBABILITY_UPDATED_EVENT",
            "SIGNAL_GENERATED_EVENT",
            "RISK_APPROVED_EVENT",
            "POSITION_OPENED_EVENT",
        }:
            event_groups[finding.category].append(finding)

    for event_name in sorted(EVENT_TERMS):
        findings = event_groups.get(event_name, [])

        if not findings:
            continue

        print()
        print(f"[{event_name}]")

        for finding in findings[:100]:
            print(
                f"  {relative(finding.path, root)}:"
                f"{finding.line}  "
                f"{finding.text}"
            )

    # --------------------------------------------------------
    # 11. Constructor signatures
    # --------------------------------------------------------

    print_header("11. IMPORTANT CONSTRUCTOR SIGNATURES")

    constructor_names = {
        "EVEngine",
        "EVRepository",
        "SignalManager",
        "SignalRuntime",
        "CapitalEngine",
        "RiskEngine",
    }

    for scanner in scanners:
        for function in scanner.functions:
            if function.name != "__init__":
                continue

            if function.class_name not in constructor_names:
                continue

            print(
                f"{relative(function.path, root)}:"
                f"{function.line}  "
                f"{function.class_name}.__init__("
                f"{', '.join(function.args)}"
                f")"
            )

    # --------------------------------------------------------
    # 12. Candidate files
    # --------------------------------------------------------

    print_header("12. CANDIDATE FILES FOR MANUAL REVIEW")

    candidate_paths = set()

    categories_to_consider = {
        "TARGET_CLASS",
        "TARGET_METHOD",
        "EVENGINE_INSTANTIATION",
        "EVREPOSITORY_INSTANTIATION",
        "SIGNALMANAGER_INSTANTIATION",
        "SIGNALRUNTIME_INSTANTIATION",
        "COMPUTE_EV_CALL",
        "EXACT_DECISIONTRACE_LOOKUP",
    }

    for finding in all_ast_findings:
        if finding.category in categories_to_consider:
            candidate_paths.add(finding.path)

    # Add files containing event/identity references.
    for finding in all_text_findings:
        if finding.category in {
            "PROBABILITY_UPDATED_EVENT",
            "SIGNAL_GENERATED_EVENT",
            "DECISION_ARTIFACT_ID",
            "DECISION_TRACE_ID",
            "ENTRY_PRICE_REFERENCE",
        }:
            candidate_paths.add(finding.path)

    for path in sorted(candidate_paths):
        print(relative(path, root))

    # --------------------------------------------------------
    # 13. Likely modification classification
    # --------------------------------------------------------

    print_header("13. PRELIMINARY MODIFICATION CLASSIFICATION")

    classification = defaultdict(list)

    for path in sorted(candidate_paths):
        path_str = relative(path, root).replace("\\", "/")
        name = path.name.lower()

        # Strong candidates
        if name == "signal_manager.py":
            classification["HIGH — SignalManager boundary"].append(path)

        elif "signal_runtime" in name:
            classification["HIGH — SignalRuntime wiring"].append(path)

        elif name in {
            "runtime.py",
            "bootstrap.py",
            "application.py",
            "container.py",
            "services.py",
            "service_registry.py",
            "main.py",
        }:
            classification["HIGH — possible application/bootstrap wiring"].append(path)

        elif name == "ev_engine.py":
            classification["HIGH — EVEngine identity-input review"].append(path)

        elif name == "ev_repository.py":
            classification["VERIFY ONLY — expected unchanged"].append(path)

        elif name == "capital_engine.py":
            classification["VERIFY ONLY — MUST remain unchanged"].append(path)

        else:
            classification["REVIEW — dependency/event/reference evidence"].append(path)

    for bucket in [
        "HIGH — SignalManager boundary",
        "HIGH — SignalRuntime wiring",
        "HIGH — possible application/bootstrap wiring",
        "HIGH — EVEngine identity-input review",
        "VERIFY ONLY — expected unchanged",
        "VERIFY ONLY — MUST remain unchanged",
        "REVIEW — dependency/event/reference evidence",
    ]:
        paths = classification.get(bucket, [])

        if not paths:
            continue

        print()
        print(bucket)

        for path in paths:
            print(f"  {relative(path, root)}")

    # --------------------------------------------------------
    # 14. Explicit safety checks
    # --------------------------------------------------------

    print_header("14. B5 SAFETY CHECKS")

    checks = {
        "EVEngine instantiated inside SignalManager":
            any(
                f.category == "EVENGINE_INSTANTIATION"
                and any(
                    cls.name == "SignalManager"
                    and cls.path == f.path
                    for scanner in scanners
                    for cls in scanner.classes
                )
                for f in ev_instantiations
            ),

        "EVRepository instantiated inside SignalManager":
            any(
                f.category == "EVREPOSITORY_INSTANTIATION"
                and any(
                    cls.name == "SignalManager"
                    and cls.path == f.path
                    for scanner in scanners
                    for cls in scanner.classes
                )
                for f in repo_instantiations
            ),

        "Explicit decision_artifact_id references already exist":
            bool(identity_groups.get("DECISION_ARTIFACT_ID")),

        "entry_price references already exist":
            bool(identity_groups.get("ENTRY_PRICE_REFERENCE")),

        "uuid.uuid4() references exist":
            bool(identity_groups.get("UUID4")),

        "timestamp identity generation references exist":
            bool(identity_groups.get("TIME_MILLISECONDS")),
    }

    for label, value in checks.items():
        print(
            f"{label}: "
            f"{'YES' if value else 'NO'}"
        )

    # --------------------------------------------------------
    # 15. Exact next manual inspection
    # --------------------------------------------------------

    print_header("15. EXACT NEXT MANUAL INSPECTION")

    print(
        """
Before editing anything, open the files reported above and inspect
these exact areas:

1. EVRepository.__init__()
2. EVEngine.__init__()
3. EVEngine.compute_ev()
4. DecisionTrace construction inside EVEngine
5. SignalManager.__init__()
6. SignalManager.handle_probability()
7. SignalRuntime.__init__()
8. SignalRuntime.start/run/registration method
9. Every SignalManager(...) call
10. Every SignalRuntime(...) call
11. Every EVEngine(...) call
12. Every EVRepository(...) call
13. Application/bootstrap/service-container construction
14. Existing imports between Layer 7 and Layer 19

The objective is to identify ONE canonical graph:

    EVRepository instance
        ↓
    EVEngine instance
        ↓
    SignalRuntime
        ↓
    SignalManager

Do not edit until this graph is verified.
"""
    )

    # --------------------------------------------------------
    # 16. Final safety report
    # --------------------------------------------------------

    print_header("16. FINAL FORENSIC STATUS")

    print(
        """
This script is READ-ONLY.

No production files were modified.

No tests were executed.

No entry_price was invented.

No EVEngine was created.

No EVRepository was created.

No DecisionTrace was created.

No candidate_id was promoted to DecisionTrace identity.

No lifecycle_trace_id was used as a selector.

No CapitalEngine ownership was changed.

The output above is the evidence to use for the next manual
implementation step.
"""
    )

    return 0


if __name__ == "__main__":
    raise SystemExit(main())