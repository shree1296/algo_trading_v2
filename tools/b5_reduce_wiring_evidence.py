from __future__ import annotations

import ast
import sys
from pathlib import Path
from datetime import datetime


# ============================================================
# CONFIGURATION
# ============================================================

DEFAULT_OUTPUT = Path(
    "PHASE2C_B5_REDUCED_WIRING_EVIDENCE.txt"
)


TARGET_FILES = [
    Path("backend_v2/layer19_capital/ev_repository.py"),
    Path("backend_v2/layer19_capital/ev_engine.py"),
    Path("backend_v2/layer19_capital/decision_trace.py"),
    Path("backend_v2/layer7_signals/signal_manager.py"),
    Path("backend_v2/layer7_signals/signal_runtime.py"),
    Path("backend_v2/layer19_capital/capital_engine.py"),
    Path("backend_v2/layer8_risk/risk_engine.py"),
]


# ============================================================
# BASIC HELPERS
# ============================================================

def read_text(path: Path) -> str:
    return path.read_text(
        encoding="utf-8",
        errors="replace",
    )


def line_number(node) -> int:
    return getattr(node, "lineno", 1)


def end_line_number(node) -> int:
    return getattr(
        node,
        "end_lineno",
        line_number(node),
    )


def source_lines(
    lines,
    start,
    end,
    indent="",
):
    result = []

    start = max(1, start)
    end = min(len(lines), end)

    for number in range(start, end + 1):
        result.append(
            f"{indent}{number:05d} | {lines[number - 1]}"
        )

    return result


def node_source(
    lines,
    node,
    before=0,
    after=0,
    indent="",
):
    start = max(
        1,
        line_number(node) - before,
    )

    end = min(
        len(lines),
        end_line_number(node) + after,
    )

    return source_lines(
        lines,
        start,
        end,
        indent=indent,
    )


def is_target_name(name: str, targets) -> bool:
    return name in targets


# ============================================================
# AST PARSING
# ============================================================

def parse_file(path: Path):
    text = read_text(path)

    try:
        tree = ast.parse(
            text,
            filename=str(path),
        )
    except SyntaxError as exc:
        return None, text, exc

    return tree, text, None


def find_class(tree, name):
    for node in ast.walk(tree):
        if (
            isinstance(node, ast.ClassDef)
            and node.name == name
        ):
            return node

    return None


def find_method(
    class_node,
    name,
):
    if class_node is None:
        return None

    for node in class_node.body:
        if (
            isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
            and node.name == name
        ):
            return node

    return None


def find_functions(
    tree,
    name,
):
    result = []

    for node in ast.walk(tree):

        if (
            isinstance(
                node,
                (ast.FunctionDef, ast.AsyncFunctionDef),
            )
            and node.name == name
        ):
            result.append(node)

    return result


def call_name(node):
    if isinstance(node, ast.Name):
        return node.id

    if isinstance(node, ast.Attribute):
        return node.attr

    return ""


def find_calls(
    tree,
    target_names,
):
    result = []

    for node in ast.walk(tree):

        if not isinstance(node, ast.Call):
            continue

        name = call_name(node.func)

        if name in target_names:
            result.append(node)

    return result


# ============================================================
# FUNCTION / CLASS CONTEXT
# ============================================================

def enclosing_context(
    tree,
    target_node,
):
    """
    Return the enclosing classes/functions for a node.
    """

    parents = []

    def walk(node, stack):

        for child in ast.iter_child_nodes(node):

            if child is target_node:
                parents.extend(stack)

            new_stack = list(stack)

            if isinstance(
                child,
                (
                    ast.ClassDef,
                    ast.FunctionDef,
                    ast.AsyncFunctionDef,
                ),
            ):
                new_stack.append(child)

            walk(
                child,
                new_stack,
            )

    walk(tree, [])

    return parents


# ============================================================
# IMPORT EXTRACTION
# ============================================================

def extract_relevant_imports(
    tree,
    keywords,
):
    results = []

    for node in tree.body:

        if isinstance(
            node,
            (ast.Import, ast.ImportFrom),
        ):

            text = ast.unparse(node)

            lower = text.lower()

            if any(
                keyword.lower() in lower
                for keyword in keywords
            ):
                results.append(
                    text
                )

    return results


# ============================================================
# SECTION WRITER
# ============================================================

def add_section(
    output,
    title,
):
    output.append("")
    output.append("=" * 100)
    output.append(title)
    output.append("=" * 100)
    output.append("")


def add_file_header(
    output,
    path,
):
    output.append(
        f"FILE: {path.as_posix()}"
    )
    output.append("")


def add_node(
    output,
    path,
    lines,
    label,
    node,
    before=0,
    after=0,
):
    output.append(
        f"[{label}]"
    )
    output.append(
        f"FILE: {path.as_posix()}"
    )
    output.append(
        f"LINES: {line_number(node)}-{end_line_number(node)}"
    )
    output.append("")

    output.extend(
        node_source(
            lines,
            node,
            before=before,
            after=after,
        )
    )

    output.append("")


# ============================================================
# FILE: EVREPOSITORY
# ============================================================

def extract_ev_repository(
    root,
    output,
):

    relative = Path(
        "backend_v2/layer19_capital/ev_repository.py"
    )

    path = root / relative

    add_section(
        output,
        "1. EVREPOSITORY — RELEVANT IMPLEMENTATION",
    )

    if not path.exists():
        output.append(
            "FILE NOT FOUND"
        )
        return

    tree, text, error = parse_file(path)

    if error:
        output.append(
            f"AST PARSE ERROR: {error}"
        )
        return

    lines = text.splitlines()

    imports = extract_relevant_imports(
        tree,
        [
            "EV",
            "repository",
            "decision",
            "trace",
        ],
    )

    if imports:
        output.append(
            "RELEVANT IMPORTS:"
        )

        for item in imports:
            output.append(
                f"    {item}"
            )

        output.append("")

    cls = find_class(
        tree,
        "EVRepository",
    )

    if cls is None:
        output.append(
            "EVRepository CLASS NOT FOUND"
        )
        return

    add_node(
        output,
        relative,
        lines,
        "EVRepository CLASS",
        cls,
    )

    init = find_method(
        cls,
        "__init__",
    )

    if init:
        add_node(
            output,
            relative,
            lines,
            "EVRepository.__init__",
            init,
            before=3,
            after=5,
        )

    lookup = find_method(
        cls,
        "get_decision_trace",
    )

    if lookup:
        add_node(
            output,
            relative,
            lines,
            "EVRepository.get_decision_trace",
            lookup,
            before=2,
            after=4,
        )

    save = find_method(
        cls,
        "save",
    )

    if save:
        add_node(
            output,
            relative,
            lines,
            "EVRepository.save",
            save,
            before=2,
            after=4,
        )


# ============================================================
# FILE: EVENGINE
# ============================================================

def extract_ev_engine(
    root,
    output,
):

    relative = Path(
        "backend_v2/layer19_capital/ev_engine.py"
    )

    path = root / relative

    add_section(
        output,
        "2. EVENGINE — RELEVANT IMPLEMENTATION",
    )

    if not path.exists():
        output.append(
            "FILE NOT FOUND"
        )
        return

    tree, text, error = parse_file(path)

    if error:
        output.append(
            f"AST PARSE ERROR: {error}"
        )
        return

    lines = text.splitlines()

    imports = extract_relevant_imports(
        tree,
        [
            "uuid",
            "decision_trace",
            "ev_repository",
            "trace_id",
            "math",
        ],
    )

    if imports:
        output.append(
            "RELEVANT IMPORTS:"
        )

        for item in imports:
            output.append(
                f"    {item}"
            )

        output.append("")

    cls = find_class(
        tree,
        "EVEngine",
    )

    if cls is None:
        output.append(
            "EVEngine CLASS NOT FOUND"
        )
        return

    init = find_method(
        cls,
        "__init__",
    )

    if init:
        add_node(
            output,
            relative,
            lines,
            "EVEngine.__init__",
            init,
            before=5,
            after=8,
        )

    compute = find_method(
        cls,
        "compute_ev",
    )

    if compute:
        add_node(
            output,
            relative,
            lines,
            "EVEngine.compute_ev — COMPLETE METHOD",
            compute,
        )

    # Search specifically for DecisionTrace construction.
    decision_trace_calls = []

    for node in ast.walk(cls):

        if isinstance(node, ast.Call):

            name = call_name(node.func)

            if name == "DecisionTrace":
                decision_trace_calls.append(node)

    for index, node in enumerate(
        decision_trace_calls,
        start=1,
    ):
        add_node(
            output,
            relative,
            lines,
            f"DecisionTrace CONSTRUCTION #{index}",
            node,
            before=15,
            after=15,
        )

    # Identity-specific evidence.
    identity_patterns = (
        "trace_id",
        "decision_artifact_id",
        "opportunity_id",
        "candidate_id",
        "lifecycle_trace_id",
        "uuid4",
        "uuid.uuid4",
        "time.time",
    )

    output.append(
        "IDENTITY-SPECIFIC LINES:"
    )
    output.append("")

    for number, line in enumerate(
        lines,
        start=1,
    ):

        lower = line.lower()

        if any(
            pattern.lower() in lower
            for pattern in identity_patterns
        ):
            output.append(
                f"{number:05d} | {line}"
            )

    output.append("")


# ============================================================
# FILE: SIGNALMANAGER
# ============================================================

def extract_signal_manager(
    root,
    output,
):

    relative = Path(
        "backend_v2/layer7_signals/signal_manager.py"
    )

    path = root / relative

    add_section(
        output,
        "3. SIGNALMANAGER — RELEVANT IMPLEMENTATION",
    )

    if not path.exists():
        output.append(
            "FILE NOT FOUND"
        )
        return

    tree, text, error = parse_file(path)

    if error:
        output.append(
            f"AST PARSE ERROR: {error}"
        )
        return

    lines = text.splitlines()

    imports = extract_relevant_imports(
        tree,
        [
            "uuid",
            "ev_engine",
            "signal_engine",
            "event",
            "probability",
        ],
    )

    if imports:

        output.append(
            "RELEVANT IMPORTS:"
        )

        for item in imports:
            output.append(
                f"    {item}"
            )

        output.append("")

    cls = find_class(
        tree,
        "SignalManager",
    )

    if cls is None:
        output.append(
            "SignalManager CLASS NOT FOUND"
        )
        return

    init = find_method(
        cls,
        "__init__",
    )

    if init:
        add_node(
            output,
            relative,
            lines,
            "SignalManager.__init__",
            init,
            before=5,
            after=8,
        )

    handle = find_method(
        cls,
        "handle_probability",
    )

    if handle:
        add_node(
            output,
            relative,
            lines,
            "SignalManager.handle_probability — COMPLETE METHOD",
            handle,
        )

    evaluate = find_method(
        cls,
        "evaluate",
    )

    if evaluate:
        add_node(
            output,
            relative,
            lines,
            "SignalManager.evaluate",
            evaluate,
        )

    output.append(
        "SIGNAL / EV / ENTRY IDENTITY LINES:"
    )
    output.append("")

    patterns = (
        "entry_price",
        "compute_ev",
        "ev_engine",
        "decision_trace_id",
        "decision_artifact_id",
        "candidate_id",
        "lifecycle_trace_id",
        "trace_id",
        "uuid.uuid4",
        "uuid4",
    )

    for number, line in enumerate(
        lines,
        start=1,
    ):

        lower = line.lower()

        if any(
            pattern.lower() in lower
            for pattern in patterns
        ):
            output.append(
                f"{number:05d} | {line}"
            )

    output.append("")


# ============================================================
# FILE: SIGNALRUNTIME
# ============================================================

def extract_signal_runtime(
    root,
    output,
):

    relative = Path(
        "backend_v2/layer7_signals/signal_runtime.py"
    )

    path = root / relative

    add_section(
        output,
        "4. SIGNALRUNTIME — RELEVANT IMPLEMENTATION",
    )

    if not path.exists():
        output.append(
            "FILE NOT FOUND"
        )
        return

    tree, text, error = parse_file(path)

    if error:
        output.append(
            f"AST PARSE ERROR: {error}"
        )
        return

    lines = text.splitlines()

    imports = extract_relevant_imports(
        tree,
        [
            "signal_manager",
            "signal_engine",
            "ev_engine",
        ],
    )

    if imports:

        output.append(
            "RELEVANT IMPORTS:"
        )

        for item in imports:
            output.append(
                f"    {item}"
            )

        output.append("")

    cls = find_class(
        tree,
        "SignalRuntime",
    )

    if cls is None:
        output.append(
            "SignalRuntime CLASS NOT FOUND"
        )
        return

    init = find_method(
        cls,
        "__init__",
    )

    if init:
        add_node(
            output,
            relative,
            lines,
            "SignalRuntime.__init__",
            init,
            before=5,
            after=10,
        )

    # Include start/stop if they exist because these sometimes
    # register subscriptions and reveal dependency flow.
    for method_name in (
        "start",
        "stop",
        "run",
    ):

        method = find_method(
            cls,
            method_name,
        )

        if method:
            add_node(
                output,
                relative,
                lines,
                f"SignalRuntime.{method_name}",
                method,
            )


# ============================================================
# DECISION TRACE
# ============================================================

def extract_decision_trace(
    root,
    output,
):

    relative = Path(
        "backend_v2/layer19_capital/decision_trace.py"
    )

    path = root / relative

    add_section(
        output,
        "5. DECISIONTRACE — IDENTITY STRUCTURE ONLY",
    )

    if not path.exists():
        output.append(
            "FILE NOT FOUND"
        )
        return

    tree, text, error = parse_file(path)

    if error:
        output.append(
            f"AST PARSE ERROR: {error}"
        )
        return

    lines = text.splitlines()

    cls = find_class(
        tree,
        "DecisionTrace",
    )

    if cls is None:
        output.append(
            "DecisionTrace CLASS NOT FOUND"
        )
        return

    # Dataclass/class declaration.
    add_node(
        output,
        relative,
        lines,
        "DecisionTrace CLASS",
        cls,
    )

    output.append(
        "IDENTITY FIELDS:"
    )
    output.append("")

    patterns = (
        "trace_id",
        "lifecycle_trace_id",
        "opportunity_id",
        "decision_artifact_id",
    )

    for number, line in enumerate(
        lines,
        start=1,
    ):

        lower = line.lower()

        if any(
            pattern.lower() in lower
            for pattern in patterns
        ):
            output.append(
                f"{number:05d} | {line}"
            )

    output.append("")


# ============================================================
# CAPITAL ENGINE
# ============================================================

def extract_capital_engine(
    root,
    output,
):

    relative = Path(
        "backend_v2/layer19_capital/capital_engine.py"
    )

    path = root / relative

    add_section(
        output,
        "6. CAPITALENGINE — EV DEPENDENCY ONLY",
    )

    if not path.exists():
        output.append(
            "FILE NOT FOUND"
        )
        return

    tree, text, error = parse_file(path)

    if error:
        output.append(
            f"AST PARSE ERROR: {error}"
        )
        return

    lines = text.splitlines()

    cls = find_class(
        tree,
        "CapitalEngine",
    )

    if cls:

        init = find_method(
            cls,
            "__init__",
        )

        if init:
            add_node(
                output,
                relative,
                lines,
                "CapitalEngine.__init__",
                init,
                before=5,
                after=10,
            )

    output.append(
        "EV-RELATED CAPITALENGINE LINES:"
    )
    output.append("")

    for number, line in enumerate(
        lines,
        start=1,
    ):

        if "ev_engine" in line.lower():
            output.append(
                f"{number:05d} | {line}"
            )

    output.append("")


# ============================================================
# RISK ENGINE
# ============================================================

def extract_risk_engine(
    root,
    output,
):

    relative = Path(
        "backend_v2/layer8_risk/risk_engine.py"
    )

    path = root / relative

    add_section(
        output,
        "7. RISKENGINE — OWNERSHIP CHECK",
    )

    if not path.exists():
        output.append(
            "FILE NOT FOUND"
        )
        return

    tree, text, error = parse_file(path)

    if error:
        output.append(
            f"AST PARSE ERROR: {error}"
        )
        return

    lines = text.splitlines()

    cls = find_class(
        tree,
        "RiskEngine",
    )

    if cls:

        init = find_method(
            cls,
            "__init__",
        )

        if init:
            add_node(
                output,
                relative,
                lines,
                "RiskEngine.__init__",
                init,
                before=5,
                after=8,
            )

    output.append(
        "EV-RELATED RISKENGINE LINES:"
    )
    output.append("")

    for number, line in enumerate(
        lines,
        start=1,
    ):

        if "ev_engine" in line.lower():
            output.append(
                f"{number:05d} | {line}"
            )

    output.append("")


# ============================================================
# PRODUCTION CONSTRUCTION DISCOVERY
# ============================================================

def extract_production_construction(
    root,
    output,
):

    add_section(
        output,
        "8. EXACT PRODUCTION SERVICE CONSTRUCTION LOCATIONS",
    )

    targets = {
        "EVEngine": [
            "EVEngine",
        ],
        "EVRepository": [
            "EVRepository",
        ],
        "SignalManager": [
            "SignalManager",
        ],
        "SignalRuntime": [
            "SignalRuntime",
        ],
        "CapitalEngine": [
            "CapitalEngine",
        ],
        "RiskEngine": [
            "RiskEngine",
        ],
    }

    files = list(
        root.joinpath("backend_v2").rglob("*.py")
    )

    for service_name, names in targets.items():

        output.append("")
        output.append(
            f"### {service_name}"
        )
        output.append("")

        found = False

        for path in files:

            if "__pycache__" in path.parts:
                continue

            if "tests" in path.parts:
                continue

            if path.name.startswith("test_"):
                continue

            tree, text, error = parse_file(path)

            if error:
                continue

            lines = text.splitlines()

            calls = find_calls(
                tree,
                names,
            )

            for call in calls:

                found = True

                relative = path.relative_to(root)

                output.append(
                    f"{relative.as_posix()}:"
                    f"{line_number(call)}"
                )

                output.extend(
                    node_source(
                        lines,
                        call,
                        before=12,
                        after=12,
                        indent="    ",
                    )
                )

                parents = enclosing_context(
                    tree,
                    call,
                )

                if parents:

                    output.append(
                        "    ENCLOSING CONTEXT:"
                    )

                    for parent in parents:

                        output.append(
                            f"        "
                            f"{type(parent).__name__}: "
                            f"{getattr(parent, 'name', '?')} "
                            f"(lines "
                            f"{line_number(parent)}-"
                            f"{end_line_number(parent)})"
                        )

                output.append("")

        if not found:
            output.append(
                "    NO PRODUCTION CONSTRUCTION FOUND"
            )


# ============================================================
# LIFECYCLE BOOTSTRAP
# ============================================================

def extract_lifecycle_bootstrap(
    root,
    output,
):

    relative = Path(
        "backend_v2/core/lifecycle.py"
    )

    path = root / relative

    add_section(
        output,
        "9. LIFECYCLE BOOTSTRAP — TARGETED CONSTRUCTION CONTEXT",
    )

    if not path.exists():
        output.append(
            "FILE NOT FOUND"
        )
        return

    tree, text, error = parse_file(path)

    if error:
        output.append(
            f"AST PARSE ERROR: {error}"
        )
        return

    lines = text.splitlines()

    target_names = {
        "EVEngine",
        "EVRepository",
        "SignalManager",
        "SignalRuntime",
        "CapitalEngine",
        "RiskEngine",
    }

    calls = []

    for node in ast.walk(tree):

        if not isinstance(node, ast.Call):
            continue

        name = call_name(node.func)

        if name in target_names:
            calls.append(node)

    if not calls:
        output.append(
            "NO TARGET SERVICE CONSTRUCTIONS FOUND IN lifecycle.py"
        )
        return

    for call in calls:

        output.append(
            f"CONSTRUCTION: {call_name(call.func)}"
        )
        output.append(
            f"LINE: {line_number(call)}"
        )
        output.append("")

        output.extend(
            node_source(
                lines,
                call,
                before=30,
                after=35,
            )
        )

        parents = enclosing_context(
            tree,
            call,
        )

        if parents:

            output.append(
                "ENCLOSING CONTEXT:"
            )

            for parent in parents:

                output.append(
                    f"    "
                    f"{type(parent).__name__}: "
                    f"{getattr(parent, 'name', '?')} "
                    f"(lines "
                    f"{line_number(parent)}-"
                    f"{end_line_number(parent)})"
                )

        output.append("")
        output.append("-" * 80)
        output.append("")


# ============================================================
# FINAL DECISION INPUT SUMMARY
# ============================================================

def add_final_summary(
    output,
):

    add_section(
        output,
        "10. WHAT MUST BE DECIDED FROM THIS EVIDENCE",
    )

    questions = [
        "Which exact production location creates EVRepository?",
        "Which exact production location creates EVEngine?",
        "Does EVEngine receive that exact EVRepository instance?",
        "Is there exactly one canonical live EVEngine?",
        "Which exact production location creates SignalManager?",
        "Which exact production location creates SignalRuntime?",
        "Does SignalRuntime receive SignalManager directly?",
        "Where should ev_engine be injected?",
        "Does lifecycle.py act as the service bootstrap?",
        "Does another container/bootstrap construct the services?",
        "Does CapitalEngine already receive the same EVEngine?",
        "Does RiskEngine depend on CapitalEngine only?",
        "Does SignalManager currently instantiate any persistence service?",
        "Does SignalManager currently instantiate EVEngine?",
        "What is the exact current EVEngine.compute_ev signature?",
        "What is the exact current DecisionTrace.trace_id assignment?",
        "Can an explicit decision_artifact_id be added without changing EV mathematics?",
        "Can existing non-B5 callers remain backward compatible?",
        "Can SignalManager accept ev_engine additively?",
        "Can SignalRuntime accept ev_engine additively?",
    ]

    for index, question in enumerate(
        questions,
        start=1,
    ):
        output.append(
            f"{index:02d}. {question}"
        )

    output.append("")
    output.append(
        "IMPORTANT:"
    )
    output.append(
        "    This report is evidence only."
    )
    output.append(
        "    No production files were modified."
    )
    output.append(
        "    No entry_price was invented."
    )
    output.append(
        "    No EVEngine was instantiated."
    )
    output.append(
        "    No DecisionTrace was created."
    )


# ============================================================
# MAIN
# ============================================================

def main():

    root = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(".")
    )

    output_path = (
        Path(sys.argv[2])
        if len(sys.argv) > 2
        else DEFAULT_OUTPUT
    )

    root = root.resolve()

    if not (
        root / "backend_v2"
    ).exists():

        print(
            "ERROR: backend_v2 directory not found."
        )

        print(
            f"Repository root checked: {root}"
        )

        return 1

    output = []

    output.append(
        "=" * 100
    )

    output.append(
        "PHASE 2C B5 — REDUCED EXACT WIRING EVIDENCE"
    )

    output.append(
        "=" * 100
    )

    output.append("")

    output.append(
        f"Repository root: {root}"
    )

    output.append(
        f"Generated: {datetime.now().isoformat(timespec='seconds')}"
    )

    output.append("")

    output.append(
        "MODE: READ-ONLY"
    )

    output.append(
        "PRODUCTION FILES MODIFIED: NONE"
    )

    output.append("")

    extract_ev_repository(
        root,
        output,
    )

    extract_ev_engine(
        root,
        output,
    )

    extract_signal_manager(
        root,
        output,
    )

    extract_signal_runtime(
        root,
        output,
    )

    extract_decision_trace(
        root,
        output,
    )

    extract_capital_engine(
        root,
        output,
    )

    extract_risk_engine(
        root,
        output,
    )

    extract_production_construction(
        root,
        output,
    )

    extract_lifecycle_bootstrap(
        root,
        output,
    )

    add_final_summary(
        output,
    )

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
    print(
        "B5 REDUCED WIRING EVIDENCE CREATED"
    )
    print("=" * 80)

    print(
        f"Output: {output_path}"
    )

    print()
    print(
        "Production code was NOT modified."
    )

    print()
    print(
        "Upload/send only:"
    )

    print(
        f"    {output_path.name}"
    )

    print()
    print(
        "Do NOT edit EVEngine, SignalManager, "
        "SignalRuntime or lifecycle.py yet."
    )

    return 0


if __name__ == "__main__":
    raise SystemExit(
        main()
    )