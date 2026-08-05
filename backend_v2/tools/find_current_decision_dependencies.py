from pathlib import Path

ROOT = Path("backend_v2")

KEYWORDS = [
    "ProbabilityManager(",
    "ScannerManager(",
    "SignalManager(",
    "ExecutionManager(",
    "probability_engine=",
    "signal_generator=",
    "execution_engine=",
    "prediction_lifecycle_manager",
    "get_latest(",
    "current_decision",
    "SIGNAL_GENERATED_EVENT",
    "PROBABILITY_UPDATED_EVENT",
    "SCANNER_CANDIDATE_EVENT",
]

matches = {}

for py in ROOT.rglob("*.py"):
    try:
        text = py.read_text(encoding="utf-8", errors="ignore")
    except Exception:
        continue

    found = []
    for kw in KEYWORDS:
        if kw in text:
            found.append(kw)

    if found:
        matches[py] = found

print("=" * 80)
print("FILES THAT MATTER")
print("=" * 80)

for file, kws in sorted(matches.items()):
    print(f"\n{file}")
    for kw in kws:
        print(f"   ✓ {kw}")

print("\n" + "=" * 80)
print("MOST IMPORTANT FILES TO SHARE")
print("=" * 80)

priority = [
    "backend_v2/core/lifecycle.py",
    "backend_v2/core/dependencies.py",
    "backend_v2/layer6_probability/probability_manager.py",
    "backend_v2/layer6_probability/probability_engine.py",
    "backend_v2/layer7_signals/signal_manager.py",
    "backend_v2/layer7_signals/signal_engine.py",
    "backend_v2/layer8_risk/risk_manager.py",
    "backend_v2/layer9_execution/execution_manager.py",
    "backend_v2/api/current_decision_router.py",
]

for p in priority:
    f = Path(p)
    if f.exists():
        print(f"✓ {p}")