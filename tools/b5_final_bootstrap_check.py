from __future__ import annotations

import ast
import sys
from pathlib import Path
from datetime import datetime


TARGETS = {
    "EVEngine",
    "EVRepository",
    "CapitalEngine",
    "CapitalCompetition",
    "OpportunityAllocator",
    "SignalManager",
    "SignalRuntime",
}


def parse(path: Path):
    try:
        text = path.read_text(
            encoding="utf-8",
            errors="replace",
        )
        return ast.parse(text, filename=str(path)), text
    except Exception:
        return None, ""


def call_name(node):
    if isinstance(node, ast.Name):
        return node.id

    if isinstance(node, ast.Attribute):
        return node.attr

    return ""


def enclosing(tree, target):
    result = []

    def walk(node, stack):
        for child in ast.iter_child_nodes(node):

            if child is target:
                result.extend(stack)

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

            walk(child, new_stack)

    walk(tree, [])

    return result


def line_window(
    lines,
    start,
    end,
    before=10,
    after=15,
):
    start = max(1, start - before)
    end = min(len(lines), end + after)

    result = []

    for n in range(start, end + 1):
        result.append(
            f"{n:05d} | {lines[n - 1]}"
        )

    return result


def main():

    root = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(".")
    ).resolve()

    output_file = (
        Path(sys.argv[2])
        if len(sys.argv) > 2
        else Path("PHASE2C_B5_FINAL_BOOTSTRAP_CHECK.txt")
    )

    if not output_file.is_absolute():
        output_file = root / output_file

    output = []

    output.append("=" * 100)
    output.append(
        "PHASE 2C B5 — FINAL BOOTSTRAP / CANONICAL EVENGINE CHECK"
    )
    output.append("=" * 100)
    output.append("")
    output.append(f"Repository: {root}")
    output.append(
        f"Generated: {datetime.now().isoformat(timespec='seconds')}"
    )
    output.append("")
    output.append("MODE: READ-ONLY")
    output.append("PRODUCTION FILES MODIFIED: NONE")
    output.append("")

    files = list(
        (root / "backend_v2").rglob("*.py")
    )

    for target in sorted(TARGETS):

        output.append("")
        output.append("=" * 100)
        output.append(
            f"TARGET: {target}"
        )
        output.append("=" * 100)
        output.append("")

        found = 0

        for path in files:

            if "__pycache__" in path.parts:
                continue

            # Tests are intentionally excluded.
            if "tests" in path.parts:
                continue

            if path.name.startswith("test_"):
                continue

            tree, text = parse(path)

            if tree is None:
                continue

            lines = text.splitlines()

            for node in ast.walk(tree):

                if not isinstance(node, ast.Call):
                    continue

                name = call_name(node.func)

                if name != target:
                    continue

                found += 1

                relative = path.relative_to(root)

                output.append(
                    f"INSTANCE #{found}"
                )

                output.append(
                    f"FILE: {relative.as_posix()}"
                )

                output.append(
                    f"LINE: {getattr(node, 'lineno', '?')}"
                )

                parents = enclosing(
                    tree,
                    node,
                )

                if parents:

                    output.append(
                        "CONTEXT:"
                    )

                    for parent in parents:

                        output.append(
                            f"    "
                            f"{type(parent).__name__}: "
                            f"{getattr(parent, 'name', '?')} "
                            f"(lines "
                            f"{getattr(parent, 'lineno', '?')}-"
                            f"{getattr(parent, 'end_lineno', '?')})"
                        )

                output.append("")

                output.append(
                    "CONSTRUCTION CONTEXT:"
                )

                start = getattr(
                    node,
                    "lineno",
                    1,
                )

                end = getattr(
                    node,
                    "end_lineno",
                    start,
                )

                output.extend(
                    "    " + line
                    for line in line_window(
                        lines,
                        start,
                        end,
                        before=12,
                        after=18,
                    )
                )

                output.append("")
                output.append("-" * 80)

        output.append("")

        if found == 0:
            output.append(
                "NO NON-TEST CONSTRUCTION FOUND"
            )
        else:
            output.append(
                f"TOTAL NON-TEST CONSTRUCTIONS: {found}"
            )

    # --------------------------------------------------------
    # Explicit dependency-container inspection
    # --------------------------------------------------------

    output.append("")
    output.append("=" * 100)
    output.append(
        "DEPENDENCY CONTAINER / FACTORY INSPECTION"
    )
    output.append("=" * 100)
    output.append("")

    dependency_file = (
        root
        / "backend_v2"
        / "core"
        / "dependencies.py"
    )

    if dependency_file.exists():

        tree, text = parse(
            dependency_file
        )

        if tree:

            lines = text.splitlines()

            for node in tree.body:

                if not isinstance(
                    node,
                    (
                        ast.FunctionDef,
                        ast.AsyncFunctionDef,
                    ),
                ):
                    continue

                if not (
                    node.name.startswith("get_")
                    or node.name.startswith("set_")
                ):
                    continue

                relevant = False

                for child in ast.walk(node):

                    if isinstance(child, ast.Call):

                        name = call_name(
                            child.func
                        )

                        if name in TARGETS:
                            relevant = True

                    if isinstance(child, ast.Name):

                        if child.id in TARGETS:
                            relevant = True

                if not relevant:
                    continue

                output.append("")
                output.append(
                    f"FUNCTION: {node.name}"
                )
                output.append(
                    f"LINES: {node.lineno}-{node.end_lineno}"
                )
                output.append("")

                output.extend(
                    line_window(
                        lines,
                        node.lineno,
                        node.end_lineno,
                        before=0,
                        after=0,
                    )
                )

                output.append("")
                output.append(
                    "-" * 80
                )

    else:

        output.append(
            "backend_v2/core/dependencies.py NOT FOUND"
        )

    # --------------------------------------------------------
    # Lifecycle bootstrap inspection
    # --------------------------------------------------------

    output.append("")
    output.append("=" * 100)
    output.append(
        "LIFECYCLE BOOTSTRAP TARGETED FUNCTIONS"
    )
    output.append("=" * 100)
    output.append("")

    lifecycle_file = (
        root
        / "backend_v2"
        / "core"
        / "lifecycle.py"
    )

    if lifecycle_file.exists():

        tree, text = parse(
            lifecycle_file
        )

        if tree:

            lines = text.splitlines()

            wanted = {
                "_bootstrap_layer19",
                "_wire_layer5_pipeline",
                "_bootstrap_layer8",
            }

            for node in ast.walk(tree):

                if not isinstance(
                    node,
                    (
                        ast.FunctionDef,
                        ast.AsyncFunctionDef,
                    ),
                ):
                    continue

                if node.name not in wanted:
                    continue

                output.append("")
                output.append(
                    f"FUNCTION: {node.name}"
                )
                output.append(
                    f"LINES: {node.lineno}-{node.end_lineno}"
                )
                output.append("")

                output.extend(
                    line_window(
                        lines,
                        node.lineno,
                        node.end_lineno,
                        before=0,
                        after=0,
                    )
                )

                output.append("")
                output.append(
                    "-" * 80
                )

    # --------------------------------------------------------
    # Canonicality checks
    # --------------------------------------------------------

    output.append("")
    output.append("=" * 100)
    output.append(
        "B5 CANONICALITY QUESTIONS"
    )
    output.append("=" * 100)
    output.append("")

    questions = [
        "1. Is EVRepository explicitly constructed in live bootstrap code?",
        "2. Is EVEngine explicitly constructed in live bootstrap code?",
        "3. Is EVEngine constructed with repository=<the same explicit EVRepository>?",
        "4. Is that EVEngine registered in the dependency container?",
        "5. Is that EVEngine registered in the service registry?",
        "6. Is CapitalEngine constructed with that same EVEngine?",
        "7. Is OpportunityAllocator constructed with that same EVEngine?",
        "8. Is CapitalCompetition constructed with that same EVEngine?",
        "9. Is SignalManager constructed with that same EVEngine?",
        "10. Is SignalRuntime constructed with that same EVEngine or an already-wired SignalManager?",
        "11. Are there any other non-test EVEngine() constructions?",
        "12. Are there any other non-test EVRepository() constructions?",
        "13. Does backend_v2/core/dependencies.py create fallback EV/Capital services?",
        "14. Is backend_v2/core/dependencies.py actually used by the live bootstrap?",
        "15. Can one authoritative EVEngine/EVRepository pair be established without changing CapitalEngine ownership?",
    ]

    output.extend(questions)

    output.append("")
    output.append("=" * 100)
    output.append(
        "IMPORTANT B5 GOVERNANCE"
    )
    output.append("=" * 100)
    output.append("")
    output.append(
        "Do NOT modify production code based on this report alone."
    )
    output.append(
        "Do NOT create entry_price."
    )
    output.append(
        "Do NOT invoke EVEngine."
    )
    output.append(
        "Do NOT create decision_artifact_id."
    )
    output.append(
        "Do NOT modify EV mathematics."
    )
    output.append(
        "Do NOT modify CapitalEngine.allocate()."
    )

    output_file.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    output_file.write_text(
        "\n".join(output),
        encoding="utf-8",
    )

    print()
    print("=" * 80)
    print(
        "B5 FINAL BOOTSTRAP CHECK CREATED"
    )
    print("=" * 80)
    print()
    print(
        output_file
    )
    print()
    print(
        "Upload ONLY this TXT for the next decision."
    )


if __name__ == "__main__":
    main()