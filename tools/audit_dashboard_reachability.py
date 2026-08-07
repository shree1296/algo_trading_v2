"""Determine reachable Dashboard-module files from the Vite host app entry."""
import re
from pathlib import Path

ROOT = Path("frontend/src")
DASH = ROOT / "Dashboard"

ENTRY = ROOT / "pages/Dashboard/DashboardPage.tsx"

from_re = re.compile(r"""\bfrom\s+["']([^"']+)["']""")
bare_re = re.compile(r"""\bimport\s+["']([^"']+)["']""")
alias_re = re.compile(r"^@/(.+)$")


def strip_query(target: str) -> str:
    return target.split("?")[0].split("#")[0]


def resolve_relative(from_file: Path, target: str) -> Path:
    parts = target.split("/")
    depth = 0
    while parts and parts[0] == "..":
        depth += 1
        parts.pop(0)
    base = from_file.parent
    for _ in range(depth):
        base = base.parent
    return base / "/".join(parts)


def find_file(path: Path) -> Path | None:
    if path.is_file():
        return path
    for suffix in (".tsx", ".ts"):
        cand = path.with_name(path.name + suffix)
        if cand.is_file():
            return cand
    for suffix in (".tsx", ".ts"):
        cand = path / f"index{suffix}"
        if cand.is_file():
            return cand
    return None


def resolve(from_file: Path, target: str) -> Path | None:
    target = strip_query(target)
    m = alias_re.match(target)
    if m:
        return DASH / m.group(1).lstrip("/")
    if target.startswith("."):
        return resolve_relative(from_file, target)
    return None  # bare package specifier


visited: set[Path] = set()
broken: list[str] = []


def walk(file: Path):
    if file in visited:
        return
    if not file.is_file():
        broken.append(str(file))
        return
    visited.add(file)
    try:
        text = file.read_text(encoding="utf-8", errors="ignore")
    except Exception:
        return
    for m in list(from_re.finditer(text)) + list(bare_re.finditer(text)):
        target = m.group(1)
        resolved_path = resolve(file, target)
        if resolved_path is None:
            continue
        rfile = find_file(resolved_path)
        if rfile is None:
            broken.append(f"{file.relative_to(ROOT)} -> {target}")
        else:
            walk(rfile)


walk(ENTRY)

print("=== REACHABLE FILES (from host Dashboard entry) ===")
for f in sorted(visited, key=lambda p: str(p)):
    print(f"  [USED] {f.relative_to(ROOT)}")

print("\n=== BROKEN IMPORTS ===")
for b in sorted(set(broken)):
    print(f"  {b}")

print("\n=== DASHBOARD MODULE FILES: USED vs DEAD ===")
for f in sorted(DASH.rglob("*")):
    if f.is_file() and f.suffix in {".tsx", ".ts", ".css"}:
        tag = "USED" if f in visited else "DEAD"
        print(f"  [{tag:4}] {f.relative_to(ROOT)}")
