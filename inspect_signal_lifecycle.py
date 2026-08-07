"""Inspect lifecycle.py for signal/layer7 related methods."""
import re
from pathlib import Path

path = Path("backend_v2/core/lifecycle.py")
lines = path.read_text(encoding="utf-8").splitlines()

print("=== Method definitions (def/async def) ===")
for i, line in enumerate(lines, 1):
    m = re.match(r"^\s*(async\s+def|def)\s+(\w+)", line)
    if m:
        print(f"{i}: {line.strip()}")

print("\n=== Signal/layer7 related lines ===")
for i, line in enumerate(lines, 1):
    if re.search(r"signal_manager|signal_engine|layer7|_initialize", line, re.IGNORECASE):
        print(f"{i}: {line}")
