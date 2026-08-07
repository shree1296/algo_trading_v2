"""Find references in kept files to modules that will be deleted."""
import re
from pathlib import Path

KEPT_DIRS = [
    "frontend/src/ai_learning",
    "frontend/src/backtesting",
    "frontend/src/portfolio",
    "frontend/src/market_intelligence",
    "frontend/src/pages",
    "frontend/src/layouts",
    "frontend/src/shared",
    "frontend/src/config",
    "frontend/src/Dashboard",
]

# Modules being deleted
DELETED_TOKENS = ["dashboard_v2", "monitoring", "opportunities", "option_analytics",
                  "settings", "executionLogHelpers"]

for d in KEPT_DIRS:
    for p in Path(d).rglob("*"):
        if p.suffix not in {".ts", ".tsx"}:
            continue
        text = p.read_text(encoding="utf-8", errors="ignore")
        for token in DELETED_TOKENS:
            for m in re.finditer(rf"from ['\"]([^'\"]*{token}[^'\"]*)['\"]", text):
                print(f"{p}: import {m.group(1)}")
