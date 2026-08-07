#!/usr/bin/env python3
"""
fix_ev_guard.py
Guard `o.ev.toFixed(2)` in ActiveOpportunityPool so it doesn't crash when the
backend returns a null/NaN expected value. Renders '—' instead.
"""
import sys

POOL_PATH = r"c:/Users/Romala/algo_trading_v2/frontend/src/Dashboard/components/ActiveOpportunityPool.tsx"

OLD = '<td><span className="ev-val">{o.ev.toFixed(2)}</span></td>'
NEW = '<td><span className="ev-val">{o.ev != null && !Number.isNaN(o.ev) ? o.ev.toFixed(2) : "—"}</span></td>'


def main() -> int:
    with open(POOL_PATH, "r", encoding="utf-8") as fh:
        content = fh.read()

    if OLD not in content:
        print("ERROR: could not locate ev cell line")
        return 1

    content = content.replace(OLD, NEW)

    with open(POOL_PATH, "w", encoding="utf-8") as fh:
        fh.write(content)

    print("OK: guarded ev value in ActiveOpportunityPool")
    return 0


if __name__ == "__main__":
    sys.exit(main())
