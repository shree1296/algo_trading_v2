"""Batch-update usePolling imports in kept-page hooks to use shared/usePolling."""
from pathlib import Path

TARGET_FILES = [
    "frontend/src/market_intelligence/hooks/useSectorRotation.ts",
    "frontend/src/market_intelligence/hooks/useRelativeStrength.ts",
    "frontend/src/market_intelligence/hooks/useMoneyFlow.ts",
    "frontend/src/market_intelligence/hooks/useMarketSummary.ts",
    "frontend/src/market_intelligence/hooks/useMarketCommentary.ts",
    "frontend/src/market_intelligence/hooks/useMarketBreadth.ts",
    "frontend/src/market_intelligence/hooks/useMarketRegime.ts",
    "frontend/src/market_intelligence/hooks/useIndustryRanking.ts",
    "frontend/src/market_intelligence/hooks/useMarketLeaders.ts",
    "frontend/src/market_intelligence/hooks/useMarketHeatmap.ts",
]

OLD = 'from "../../dashboard_v2/Hooks/usePolling"'
NEW = 'from "../../shared/hooks/usePolling"'

for rel in TARGET_FILES:
    p = Path(rel)
    if not p.exists():
        print(f"MISSING: {rel}")
        continue
    text = p.read_text(encoding="utf-8")
    if OLD in text:
        updated = text.replace(OLD, NEW)
        p.write_text(updated, encoding="utf-8")
        print(f"UPDATED: {rel}")
    else:
        print(f"NO_MATCH: {rel}")

print("Done.")
