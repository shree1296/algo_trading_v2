#!/usr/bin/env python3
"""Find importers of legacy Layer 8 capital modules before their ownership removal."""
from __future__ import annotations

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BACKEND = ROOT / "backend_v2"

TARGETS = [
    "layer8_risk.capital_manager",
    "layer8_risk.position_sizer",
    "from .capital_manager",
    "from .position_sizer",
]

found = False
for dp, _dn, fn in os.walk(BACKEND):
    for f in fn:
        if not f.endswith(".py"):
            continue
        p = Path(dp) / f
        if "layer8_risk" in p.as_posix():
            continue  # skip the modules themselves + siblings
        text = p.read_text(encoding="utf-8", errors="ignore")
        for t in TARGETS:
            if t in text:
                for i, ln in enumerate(text.splitlines(), 1):
                    if t in ln:
                        print(f"{p.relative_to(ROOT)}:{i}: {ln.strip()}")
                        found = True

if not found:
    print("No external importers found.")

