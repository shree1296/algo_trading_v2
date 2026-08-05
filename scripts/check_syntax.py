"""Utility: check Python syntax of a given file without importing."""
import ast
import sys


def main() -> None:
    if len(sys.argv) < 2:
        print("usage: python check_syntax.py <file.py>")
        sys.exit(2)
    path = sys.argv[1]
    try:
        with open(path, "r", encoding="utf-8") as f:
            source = f.read()
        ast.parse(source)
        print(f"OK: {path} is syntactically valid")
    except SyntaxError as exc:
        print(f"SYNTAX ERROR in {path}: {exc}")
        sys.exit(1)


if __name__ == "__main__":
    main()
