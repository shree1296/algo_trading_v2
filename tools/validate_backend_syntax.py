"""Backend Python syntax validation for Dashboard Section 3 / Opportunity Pool.

Validates syntactic correctness of the backend files touched by the
Dashboard real-time data work. This is a read-only check — never imports
or executes business logic.

Usage:
    python tools/validate_backend_syntax.py
"""

import ast
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

RELEVANT_FILES = [
    "backend_v2/services/opportunities_service.py",
    "backend_v2/api/opportunity_mapper.py",
    "backend_v2/services/portfolio_service.py",
]


def main() -> int:
    ok = True
    checked = 0
    for rel in RELEVANT_FILES:
        p = ROOT / rel
        if not p.exists():
            print(f"MISSING  {rel}")
            ok = False
            continue
        try:
            with p.open("r", encoding="utf-8") as fh:
                src = fh.read()
            ast.parse(src, filename=str(p))
            print(f"OK       {rel}")
            checked += 1
        except SyntaxError as e:
            print(f"SYNTAX   {rel}: line {e.lineno}: {e.msg}")
            ok = False
        except Exception as e:  # noqa: BLE001
            print(f"ERROR    {rel}: {e}")
            ok = False

    print(f"\nChecked {checked} file(s).")
    if not ok:
        print("RESULT: FAIL")
        return 1
    print("RESULT: PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())

