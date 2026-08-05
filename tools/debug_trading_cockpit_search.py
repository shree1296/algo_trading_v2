from pathlib import Path
import sys

root = Path(__file__).resolve().parents[1]
search_dirs = [root / "frontend", root / "backend_v2"]
terms = [
    "useCurrentDecision",
    "useScannerLeaderboard",
    "usePortfolio",
    "useBrokerStatus",
    "useAIReasoning",
    "CurrentDecisionService",
    "current_decision_service",
    "current-decision",
    "ai/reasoning",
    "connection-status",
    "monitoring/health",
]

for term in terms:
    print(f"\n=== {term} ===")
    found = False
    for search_dir in search_dirs:
        if not search_dir.exists():
            continue
        for path in sorted(search_dir.rglob("*")):
            if not path.is_file():
                continue
            if path.suffix.lower() not in {".py", ".ts", ".tsx", ".js", ".jsx", ".md", ".json"}:
                continue
            try:
                text = path.read_text(encoding="utf-8", errors="ignore")
            except Exception:
                continue
            if term in text:
                found = True
                rel = path.relative_to(root)
                print(rel)
    if not found:
        print("No matches")
