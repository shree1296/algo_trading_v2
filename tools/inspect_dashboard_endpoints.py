"""Inspect dashboard-relevant API endpoints and their response shapes.

No editing. Read-only exploration for Phase 2 dashboard data wiring.
"""
from __future__ import annotations

import re
from pathlib import Path

ROOT = Path("backend_v2/api")

PATTERNS = {
    "regime": re.compile(r"def\s+.*regime.*|@router\.(?:get|post).*regime"),
    "market": re.compile(r"@router\.(?:get|post).*market"),
    "current-decision": re.compile(r"def\s+.*current_decision|@router\.(?:get|post).*current"),
    "scanner": re.compile(r"@router\.(?:get|post).*scanner"),
    "capital": re.compile(r"@router\.(?:get|post).*capital"),
    "insights": re.compile(r"@router\.(?:get|post).*insights"),
    "monitoring": re.compile(r"@router\.(?:get|post).*monitoring"),
}

for py in sorted(ROOT.glob("*_router.py")) + sorted(ROOT.glob("*.py")):
    if py.name in ("__init__.py",):
        continue
    try:
        text = py.read_text(encoding="utf-8", errors="ignore")
    except Exception:
        continue
    hits = []
    for label, pat in PATTERNS.items():
        for m in pat.finditer(text):
            line_no = text[: m.start()].count("\n") + 1
            line = text.splitlines()[line_no - 1].strip()
            hits.append((label, line_no, line))
    if hits:
        print(f"\n### {py.relative_to('backend_v2')}")
        for label, ln, line in hits:
            print(f"  [{ln}] ({label}) {line}")
