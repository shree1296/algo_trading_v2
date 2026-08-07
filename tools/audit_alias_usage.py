"""Audit usage of the '@' path alias across kept directories.

The vite `@` alias maps to `src/Dashboard`. If any kept (non-Dashboard) file uses
`@/...`, we must know before deleting Dashboard scaffolding. This script reports
every `@/` import found in kept source dirs.
"""
import re
from pathlib import Path

ROOT = Path("frontend/src")

KEPT_DIRS = [
    "ai_learning",
    "backtesting",
    "portfolio",
    "market_intelligence",
    "pages",
    "shared",
    "layouts",
    "config",
]

# Matches `from "@/..."` and `import "@/..."` and `import X from "@/..."`
pat = re.compile(r"""['"](@/[^'"]+)['"]""")

found = False
for d in KEPT_DIRS:
    base = ROOT / d
    if not base.exists():
        continue
    for p in base.rglob("*"):
        if p.suffix not in {".ts", ".tsx"}:
            continue
        try:
            text = p.read_text(encoding="utf-8", errors="ignore")
        except Exception:
            continue
        hits = pat.findall(text)
        if hits:
            found = True
            print(f"{p.relative_to(ROOT)} -> {sorted(set(hits))}")

if not found:
    print("OK: No kept (non-Dashboard) file uses the '@' alias.")
