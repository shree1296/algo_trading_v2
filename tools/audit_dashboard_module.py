"""Trace which Dashboard module files are referenced from the Vite app entry."""
import re
from pathlib import Path

ROOT = Path("frontend/src")
DASH = ROOT / "Dashboard"

# Entry point used by the Vite host app
ENTRY = ROOT / "pages/Dashboard/DashboardPage.tsx"

import_re = re.compile(r"import[^\"']*?[\"']([^\"']+)[\"']")
aliased = re.compile(r"^@/(.+)$")


def resolve_import(from_file: Path, target: str) -> Path | None:
    """Resolve an import target from a source file's directory."""
    m = aliased.match(target)
    if m:
        # @ maps to src/Dashboard
        return DASH / m.group(1).lstrip("/")
    if target.startswith("."):
        prefix = target
        depth = 0
        while prefix.startswith(".."):
            depth += 1
            prefix = prefix[2:]
        base = from_file.parent
        for _ in range(depth):
            base = base.parent
        return base / prefix
    return None


def find_file(path: Path) -> Path | None:
    candidates = [path, path.with_suffix(".tsx"), path.with_suffix(".ts")]
    for c in candidates:
        if c.is_file():
            return c
    return None


visited = set()
missing = []
walked = []


def walk(file: Path):
    if file in visited:
        return
    if not file.is_file():
        missing.append(str(file))
        return
    visited.add(file)
    walked.append(str(file.relative_to(ROOT)))
    try:
        text = file.read_text(encoding="utf-8", errors="ignore")
    except Exception:
        return
    for m in import_re.finditer(text):
        target = m.group(1)
        resolved = resolve_import(file, target)
        if resolved is None:
            continue
        rfile = find_file(resolved)
        if rfile is None:
            missing.append(f"{file.relative_to(ROOT)} -> {target}")
        else:
            walk(rfile)


walk(ENTRY)

print("=== Files reached from Vite Dashboard entry ===")
for f in sorted(walked):
    print(f"  {f}")
print(f"\nTotal reached: {len(walked)}")

print("\n=== Missing/broken imports ===")
for m in sorted(set(missing)):
    print(f"  {m}")
print(f"\nTotal missing: {len(set(missing))}")

# List all Dashboard module files and mark which are reached
print("\n=== Dashboard module files ===")
for f in sorted(DASH.rglob("*")):
    if f.is_file() and f.suffix in {".tsx", ".ts", ".css"}:
        rel = f.relative_to(ROOT)
        mark = "REACHED" if f in visited else "DEAD   "
        print(f"  [{mark}] {rel}")
