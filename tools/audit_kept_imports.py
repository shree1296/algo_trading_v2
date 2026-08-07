"""Audit kept files for imports that reference legacy/deleted module roots."""
import re
from pathlib import Path

ROOT = Path("frontend/src")

# Directories that are being deleted (legacy modules)
DELETED_DIRS = {
    "dashboard_v2",
    "opportunities",
    "option_analytics",
    "monitoring",
    "settings",
    "components",
    "hooks",
}

# Kept roots (files that must only reference shared/kept modules)
KEPT_PATHS = [
    "pages",
    "portfolio",
    "market_intelligence",
    "ai_learning",
    "backtesting",
    "shared",
    "layouts",
    "config",
    "Dashboard",
    "App.tsx",
    "main.tsx",
]

import_re = re.compile(r"from\s+['\"]([^'\"]+)['\"]")


def is_relative(target: str):
    return target.startswith(".")


def resolve_relative(from_file: Path, target: str):
    """Resolve a relative import target to an absolute (Path) if possible."""
    prefix = target
    depth = 0
    while prefix.startswith(".."):
        depth += 1
        prefix = prefix[2:]
    base = from_file.parent
    for _ in range(depth):
        base = base.parent
    return base / prefix


issues = []

for kept in KEPT_PATHS:
    p = ROOT / kept
    if p.is_file():
        files = [p]
    elif p.is_dir():
        files = [f for f in p.rglob("*") if f.is_file() and f.suffix in {".ts", ".tsx"}]
    else:
        continue

    for f in files:
        try:
            text = f.read_text(encoding="utf-8", errors="ignore")
        except Exception:
            continue

        for m in import_re.finditer(text):
            target = m.group(1)
            if not is_relative(target):
                continue
            resolved = resolve_relative(f, target)
            relparts = resolved.relative_to(ROOT).parts if ROOT in resolved.parents else None

            # Only flag imports that resolve to a TOP-LEVEL deleted dir
            if relparts and len(relparts) >= 1 and relparts[0] in DELETED_DIRS:
                issues.append((str(f.relative_to(ROOT)), target, str(resolved.relative_to(ROOT))))

if issues:
    print("=== ISSUES: imports referencing deleted module roots ===")
    for src, imp, resolved in sorted(issues):
        print(f"  {src}\n      -> {imp}\n      -> resolves to {resolved}")
    print(f"\nTotal issues: {len(issues)}")
else:
    print("OK: No kept file imports reference deleted module roots.")
