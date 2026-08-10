"""CAP-003 C2 verification scan — find all references to capital/risk/capital_orchestrator.

Non-destructive. Prints classified references to help the implementation.
"""
import os
import re

ROOT = os.path.join("backend_v2")

PATTERNS = {
    "RiskRuntime/risk_runtime": r"RiskRuntime|risk_runtime",
    "capital_orchestrator": r"capital_orchestrator",
    "CAPITAL_ALLOCATED_EVENT": r"CAPITAL_ALLOCATED_EVENT",
    "CAPITAL_REJECTED_EVENT": r"CAPITAL_REJECTED_EVENT",
    "CapitalManager(": r"CapitalManager\s*\(",
    "PositionSizer(": r"PositionSizer\s*\(",
    "capital_manager": r"capital_manager",
    "position_sizer": r"position_sizer",
    "can_allocate(": r"can_allocate\s*\(",
    "deallocate(": r"deallocate\s*\(",
    "record_loss(": r"record_loss\s*\(",
    "LIQUIDITY_APPROVED_EVENT": r"LIQUIDITY_APPROVED_EVENT",
}

# Group sections
sections = {
    "core": r"core",
    "layer8": r"layer8_risk",
    "layer19": r"layer19_capital",
    "services": r"services",
    "api": r"api",
    "tests": r"tests",
    "other": r".*",
}

def walk_py(top):
    for dirpath, dirnames, filenames in os.walk(top):
        dirnames[:] = [d for d in dirnames if d not in ("__pycache__", "node_modules", ".git")]
        for fn in filenames:
            if fn.endswith(".py"):
                yield os.path.join(dirpath, fn)

results = {}
for pat_key, pattern in PATTERNS.items():
    regex = re.compile(pattern)
    matches = []
    for path in walk_py(ROOT):
        try:
            with open(path, "r", encoding="utf-8", errors="ignore") as f:
                content = f.read()
        except Exception:
            continue
        for lineno, line in enumerate(content.splitlines(), 1):
            if regex.search(line):
                matches.append((path, lineno, line.strip()))
    results[pat_key] = matches

for pat_key, matches in results.items():
    print(f"\n{'='*80}\n### {pat_key}  ({len(matches)} matches)\n{'='*80}")
    unique_files = set()
    for path, lineno, line in matches:
        unique_files.add(path)
        print(f"  {path}:{lineno}: {line}")
    print(f"  -- files: {sorted(unique_files)}")
