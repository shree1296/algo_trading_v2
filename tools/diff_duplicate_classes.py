from __future__ import annotations

"""tools/diff_duplicate_classes.py

Detects duplicate *top-level* class names across the backend and prints
where each duplicate class is defined.

This script does not attempt to refactor; it only helps you build a diff/
comparison workflow for classes that are duplicated by name.

Usage:
    python tools/diff_duplicate_classes.py

Options (optional):
    --base backend       (default)
    --min-dup 2          (default)

Notes:
- Only top-level `class X:` declarations are considered.
- Parsing failures are ignored (best-effort auditor).
"""

import argparse
import ast
from pathlib import Path
from collections import defaultdict
from typing import Dict, List


def iter_python_files(base: Path) -> List[Path]:
    ignored = {
        "venv",
        ".venv",
        "node_modules",
        "site-packages",
        "__pycache__",
        ".pytest_cache",
        "build",
        "dist",
        "reports",
        "coverage",
        "htmlcov",
        ".mypy_cache",
        ".ruff_cache",
        "generated",
        ".git",
    }
    out: List[Path] = []

    for p in base.rglob("*.py"):
        if ignored.intersection(p.parts):
            continue
        out.append(p)
    return sorted(out)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="backend")
    ap.add_argument("--min-dup", type=int, default=2)
    args = ap.parse_args()

    base = Path(args.base)
    py_files = iter_python_files(base)

    # class_name -> [file paths]
    classes: Dict[str, List[str]] = defaultdict(list)

    for file in py_files:
        try:
            src = file.read_text(encoding="utf-8", errors="ignore")
            tree = ast.parse(src)
        except Exception:
            continue

        for node in tree.body:
            if isinstance(node, ast.ClassDef):
                classes[node.name].append(str(file))

    duplicates = {k: v for k, v in classes.items() if len(v) >= args.min_dup}

    for cls_name in sorted(duplicates.keys()):
        files = duplicates[cls_name]
        print("\nCLASS:", cls_name)
        for f in files:
            print("  ", f)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())

