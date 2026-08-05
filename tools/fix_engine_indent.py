"""Repair indentation corruption in feature_engine.py.

The edit_file tool strips leading whitespace from replacement lines, which
breaks indentation inside class/function bodies. This script repairs:

1. Any `vector = {` line at column 0 inside build_feature_vector -> 8 spaces.
2. Any `@staticmethod` decorator at column 0 inside the class -> 4 spaces.

It is line-based and works with CRLF or LF line endings.
"""

import pathlib

TARGET = pathlib.Path(__file__).resolve().parents[1] / "backend_v2" / "layer4_features" / "feature_engine.py"


def main() -> None:
    source = TARGET.read_text(encoding="utf-8")
    normalized = source.replace("\r\n", "\n")
    lines = normalized.split("\n")
    fixed = 0

    in_class = False
    for index, line in enumerate(lines):
        stripped = line.strip()
        # Detect class start at module level
        if stripped.startswith("class ") and not line.startswith(" ") and not line.startswith("\t"):
            in_class = True
            continue
        if not in_class:
            continue

        # 1. Misplaced @staticmethod decorators at column 0
        if stripped == "@staticmethod" and line.startswith("@"):
            lines[index] = "    @staticmethod"
            fixed += 1
            continue

        # 2. `vector = {` at column 0 (should be inside build_feature_vector, 8 spaces)
        if stripped.startswith("vector = {") and line.startswith("vector"):
            lines[index] = "        " + line
            fixed += 1
            continue

    updated = "\n".join(lines)
    TARGET.write_text(updated, encoding="utf-8")
    print(f"Fixed {fixed} indentation issue(s).")


if __name__ == "__main__":
    main()
