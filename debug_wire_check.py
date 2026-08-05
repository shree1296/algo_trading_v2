"""Find where _wire_layer5_pipeline is called and whether layer5 is wired."""
import os
import re

ROOT = os.getcwd()

# 1. Find all references to _wire_layer5_pipeline across the repo
print("=== References to _wire_layer5_pipeline ===")
for dirpath, dirs, files in os.walk("backend_v2"):
    if any(s in dirpath for s in ("__pycache__", ".git", "node_modules")):
        continue
    for f in files:
        if not f.endswith(".py"):
            continue
        path = os.path.join(dirpath, f)
        try:
            with open(path, "r", encoding="utf-8", errors="ignore") as fh:
                for i, line in enumerate(fh, 1):
                    if "_wire_layer5_pipeline" in line:
                        print(f"{path}:{i}: {line.rstrip()}")
        except Exception:
            pass

# 2. Check where bootstrap() or _wire_layer5 is invoked
print("\n=== Callers invoking _wire_layer5_pipeline (call sites) ===")
for dirpath, dirs, files in os.walk("backend_v2"):
    if any(s in dirpath for s in ("__pycache__", ".git", "node_modules")):
        continue
    for f in files:
        if not f.endswith(".py"):
            continue
        path = os.path.join(dirpath, f)
        try:
            with open(path, "r", encoding="utf-8", errors="ignore") as fh:
                for i, line in enumerate(fh, 1):
                    stripped = line.strip()
                    # a call site (not def, not comment mentioning it)
                    if "_wire_layer5_pipeline()" in line or "self._wire_layer5_pipeline()" in line:
                        print(f"{path}:{i}: {line.rstrip()}")
        except Exception:
            pass

# 3. Check whether bootstrap calls _wire_layer5_pipeline anywhere
print("\n=== Search '_wire_layer5_pipeline' as a call in all files (incl non .py) ===")
for dirpath, dirs, files in os.walk("backend_v2"):
    if any(s in dirpath for s in ("__pycache__", ".git", "node_modules")):
        continue
    for f in files:
        path = os.path.join(dirpath, f)
        try:
            with open(path, "r", encoding="utf-8", errors="ignore") as fh:
                content = fh.read()
            if "_wire_layer5_pipeline()" in content or "self._wire_layer5_pipeline()" in content:
                print(f"CALL SITE in {path}")
        except Exception:
            pass
