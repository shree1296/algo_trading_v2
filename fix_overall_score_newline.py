#!/usr/bin/env python3
"""Fix the jammed .overall-score b / small rules (missing newline)."""
import sys

CSS_PATH = r"c:/Users/Romala/algo_trading_v2/frontend/src/Dashboard/styles/dashboard.css"

MARKER = 'color: var(--dash-tone); }.dashboard-page-root .overall-score small'


def main() -> int:
    with open(CSS_PATH, "r", encoding="utf-8") as fh:
        content = fh.read()

    if MARKER not in content:
        print("INFO: marker not found (may already be fixed)")
        return 0

    content = content.replace(MARKER, 'color: var(--dash-tone); }\n.dashboard-page-root .overall-score small')

    with open(CSS_PATH, "w", encoding="utf-8") as fh:
        fh.write(content)

    print("OK: added newline between .overall-score b and .overall-score small")
    return 0


if __name__ == "__main__":
    sys.exit(main())
