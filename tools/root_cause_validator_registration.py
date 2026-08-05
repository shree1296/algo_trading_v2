"""tools/root_cause_validator_registration.py

Reports step/layer validator modules that appear unreachable by layer orchestrators.

Previous implementation compared filename stems against master_validator.py text which
produced many false positives.

This version statically extracts step validator reachability from:
- backend/tests/layer*/layer*_validator.py:
  - hardcoded `steps = [(module_path, class_name, step_no), ...]`
  - dynamic globs like `glob("step_*_validator.py")`

It then compares discovered reachable validator *module paths* vs all existing
`backend/tests/layer*/step_*_validator.py` / `backend/tests/layer*/*_validator.py`.

Note: This is an auditor; it does not execute code.
"""

from __future__ import annotations

from pathlib import Path
import ast
import re
from typing import Iterable, Set


ROOT = Path(__file__).resolve().parents[1]
TESTS_ROOT = ROOT / "backend" / "tests"


def iter_python_files() -> Iterable[Path]:
    yield from TESTS_ROOT.rglob("*.py")


def is_step_validator(path: Path) -> bool:
    # Primary universe: backend/tests/layerX/step_*_validator.py
    if "layer" not in path.parts:
        return False
    return path.name.startswith("step_") and path.name.endswith("_validator.py")


def module_path_from_file(path: Path) -> str:
    rel = path.relative_to(TESTS_ROOT.parent)  # backend/...
    # rel like: backend/tests/layer2/step_01_x_validator.py
    parts = [p for p in rel.parts]
    if parts[-1].endswith(".py"):
        parts[-1] = parts[-1][:-3]
    return ".".join(parts)


def extract_step_modules_from_ast(tree: ast.AST) -> Set[str]:
    """Extract literal strings that look like module paths."""
    found: Set[str] = set()

    class Visitor(ast.NodeVisitor):
        def visit_Call(self, node: ast.Call) -> None:
            # Capture importlib.import_module("backend.tests.layerX....") patterns
            if isinstance(node.func, ast.Attribute):
                if node.func.attr == "import_module":
                    if node.args and isinstance(node.args[0], ast.Constant) and isinstance(
                        node.args[0].value, str
                    ):
                        s = node.args[0].value
                        if s.startswith("backend.tests."):
                            found.add(s)

            self.generic_visit(node)

        def visit_Constant(self, node: ast.Constant) -> None:
            if isinstance(node.value, str):
                s = node.value
                if s.startswith("backend.tests.") and "step_" in s and "_validator" in s:
                    found.add(s)

        def visit_List(self, node: ast.List) -> None:
            # If code builds a `steps = [("backend.tests...step_01..._validator", "FooValidator", 1), ...]`
            # then we’ll likely catch the backend.tests.* constants anyway.
            self.generic_visit(node)

    Visitor().visit(tree)

    return found


def extract_reachable_validators_from_layer_orchestrator(layer_validator: Path) -> Set[str]:
    """Static extraction from a single layer orchestrator."""
    reachable: Set[str] = set()
    try:
        src = layer_validator.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return reachable

    try:
        tree = ast.parse(src)
    except SyntaxError:
        return reachable

    reachable |= extract_step_modules_from_ast(tree)

    # Handle simplistic f-string module construction patterns like:
    # module_path = f"backend.tests.layer3.{path.stem}"
    # We cannot fully evaluate, but we can treat any "path.stem"-based glob
    # as reachable *if* the file names match step_*_validator.py.
    # We'll mark the orchestrator as using glob by heuristics.
    if re.search(r"glob\(\s*['\"]step_\*\_validator\.py['\"]\s*\)", src):
        # Then every step_*_validator.py under that layer directory is reachable.
        # Example orchestrator path: backend/tests/layer3/layer3_validator.py
        layer_dir = layer_validator.parent
        for p in layer_dir.glob("step_*_validator.py"):
            reachable.add(module_path_from_file(p))

    return reachable


def all_step_validator_modules() -> Set[str]:
    mods: Set[str] = set()
    for p in iter_python_files():
        if is_step_validator(p):
            mods.add(module_path_from_file(p))
    return mods


def find_layer_orchestrators() -> Set[Path]:
    orchestrators: Set[Path] = set()
    # backend/tests/layerX/layerX_validator.py
    for p in TESTS_ROOT.rglob("layer*/layer*_validator.py"):
        orchestrators.add(p)
    return orchestrators


def main() -> None:
    reachable: Set[str] = set()
    orchestrators = sorted(find_layer_orchestrators())

    for orch in orchestrators:
        reachable |= extract_reachable_validators_from_layer_orchestrator(orch)

    universe = all_step_validator_modules()
    unreachable = sorted(universe - reachable)

    print("\n=== UNREACHABLE STEP VALIDATORS (static analysis) ===\n")
    print(f"Total step validators found: {len(universe)}")
    print(f"Reachable from layer orchestrators: {len(reachable)}")
    print(f"Unreachable (potentially not wired/registered): {len(unreachable)}")

    for m in unreachable:
        print(m)


if __name__ == "__main__":
    main()

