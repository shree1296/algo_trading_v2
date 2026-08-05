"""Audit helper: find route declarations and path references for Phase 1 P0 fix verification."""
import glob
import re
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

print("=== [1] Portfolio route declarations in backend ===")
for f in glob.glob(os.path.join(ROOT, "backend_v2/**/*.py"), recursive=True):
    try:
        txt = open(f, encoding="utf-8", errors="ignore").read()
    except Exception:
        continue
    for m in re.finditer(r'@router\.(?:get|post|put|delete|websocket)\((["\'])([^"\']+)\1', txt):
        path = m.group(2)
        if "portfolio" in path or "monitoring" in path or "v2/portfolio" in path:
            print(f"  {os.path.relpath(f, ROOT)} -> {path}")

print("\n=== [2] application.py include_router prefix mount points ===")
app_file = os.path.join(ROOT, "backend_v2", "core", "application.py")
txt = open(app_file, encoding="utf-8", errors="ignore").read()
for i, line in enumerate(txt.splitlines(), 1):
    if "include_router" in line:
        print(f"  L{i}: {line.strip()}")

print("\n=== [3] Frontend API path references (portfolio / monitoring / broker / analytics / current-decision / ai / ws) ===")
for f in glob.glob(os.path.join(ROOT, "frontend/src/**/*.{ts,tsx}"), recursive=True):
    try:
        txt = open(f, encoding="utf-8", errors="ignore").read()
    except Exception:
        continue
    for m in re.finditer(r'(["\'])(\/api\/v[12][^"\']*)\1', txt):
        print(f"  {os.path.relpath(f, ROOT)} -> {m.group(2)}")
    for m in re.finditer(r'(["\'])(\/api\/v2\/ws[^"\']*)\1', txt):
        print(f"  {os.path.relpath(f, ROOT)} -> {m.group(2)}")

print("\n=== [4] Any references to the broken double-prefix paths ===")
for f in glob.glob(os.path.join(ROOT, "**/*.{py,ts,tsx,md}"), recursive=True):
    if "node_modules" in f or ".git" in f:
        continue
    try:
        txt = open(f, encoding="utf-8", errors="ignore").read()
    except Exception:
        continue
    for pat in ["/api/v2/v2/portfolio", "/api/v1/api/v1/monitoring"]:
        if pat in txt:
            for i, line in enumerate(txt.splitlines(), 1):
                if pat in line:
                    print(f"  {os.path.relpath(f, ROOT)} L{i}: {line.strip()}")

