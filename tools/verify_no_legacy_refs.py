"""Verify no kept frontend source references deleted legacy modules.

This is the authoritative check. It resolves relative imports to actual Paths
and only flags imports whose RESOLVED top-level directory is a deleted module
root (dashboard_v2, opportunities, option_analytics, monitoring, settings,
components, hooks). It also flags textual references to legacy Trading Cockpit
component identifiers that no longer exist.

NOTE: Emits only real problems. Legitimate words like "opportunities",
"monitoring" (shared monitoringApi), BOTLOG_WS_URL (shared MarketStreamProvider)
are NOT flagged because they either (a) resolve into kept modules or (b) are
legitimate shared infrastructure.
"""
import re
from pathlib import Path

ROOT = Path("frontend/src")

# Top-level dirs that are deleted (imports resolving here are broken)
DELETED_DIRS = {"dashboard_v2", "opportunities", "option_analytics",
                "monitoring", "settings", "components", "hooks"}

# Legacy Trading Cockpit component/module identifiers that should not appear
# as imports anywhere in kept source.
LEGACY_IMPORT_TOKENS = [
    "TradingCockpit",
    "ScannerCockpit",
    "BotLog",
    "RecentTrades",
    "PositionMonitor",
    "ExecutionJourney",
    "ExecutionTimeline",
    "ScannerProgress",
    "TradeJourney",
    "useTradingCockpitStream",
    "TradingCockpitProvider",
    "executionLogHelpers",
    "CurrentDecisionCard",
    "WinningEdgeCard",
    "BrokerConnectionCard",
    "useCurrentDecision",
]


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


issues = []

for p in ROOT.rglob("*"):
    if p.suffix not in {".ts", ".tsx"}:
        continue
    try:
        text = p.read_text(encoding="utf-8", errors="ignore")
    except Exception:
        continue

    # 1) Relative imports resolving into a deleted top-level dir
    for m in re.finditer(r"""from\s+["'](\.[^"']+)["']""", text):
        target = m.group(1)
        resolved = resolve_relative(p, target)
        try:
            rel = resolved.relative_to(ROOT)
        except ValueError:
            continue
        if rel.parts and rel.parts[0] in DELETED_DIRS:
            issues.append((str(p.relative_to(ROOT)), f"import->{target} resolves to {rel}"))

    # 2) Legacy Trading Cockpit identifiers used as imports
    for tok in LEGACY_IMPORT_TOKENS:
        if re.search(rf"\bfrom\s+[^'\"\n]*{tok}", text) or re.search(
            rf"\bimport\s+[^'\"\n]*{tok}", text
        ):
            issues.append((str(p.relative_to(ROOT)), f"legacy-import:{tok}"))

if issues:
    print("=== LEGACY REFERENCES FOUND ===")
    for f, why in sorted(set(issues)):
        print(f"  {f}  [{why}]")
    print(f"\nTotal: {len(set(issues))}")
else:
    print("OK: No kept file references deleted module roots or legacy cockpit.")
