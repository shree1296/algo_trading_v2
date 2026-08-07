"""Delete all legacy/removed frontend modules and dead files.

Deletes:
  - Entire legacy module directories (dashboard_v2, opportunities, option_analytics,
    monitoring, settings, components, hooks)
  - shared/utils/executionLogHelpers.ts (legacy Trading Cockpit helper)
  - Dead Dashboard-module scaffolding files (verified unreachable from the host
    Vite Dashboard entry via tools/audit_dashboard_reachability.py)

NOTE: The following Dashboard files are USED by the host Dashboard page and are
KEPT: AIInsights.tsx, AiInsightsPanel.tsx, CapitalStatus.tsx,
CapitalStatusPanel.tsx, CapitalProgressBar.tsx, and all other reachable
components under Dashboard/app/components/.
"""
import shutil
from pathlib import Path

ROOT = Path("frontend/src")

# Entire directories to remove.
# ai_learning/, backtesting/, portfolio/, market_intelligence/, pages/, shared/,
# layouts/, config/, Dashboard/ are KEPT (production pages + shell).
DIRS = [
    "dashboard_v2",      # legacy Trading Cockpit
    "opportunities",
    "option_analytics",
    "monitoring",
    "settings",
    "components",        # legacy demo components dir
    "hooks",             # legacy hooks dir (useIndexStream, useMarketMonitorData, legacy/)
]

# Individual legacy files to remove.
FILES = [
    "shared/utils/executionLogHelpers.ts",
]

# Dead Dashboard-module scaffolding files (verified unreachable).
DASHBOARD_DEAD = [
    "Dashboard/hooks/useDashboard.ts",
    "Dashboard/providers/DashboardProvider.tsx",
    "Dashboard/services/dashboard.service.ts",
    "Dashboard/types/dashboard.types.ts",
    "Dashboard/app/page.tsx",                 # Next.js page with broken @/components/AppNav import
    "Dashboard/app/layout.tsx",
    "Dashboard/app/not-found.tsx",
    "Dashboard/app/components/DashboardHeader.tsx",
    "Dashboard/app/components/LiveTradingObjective-index.tsx",
    "Dashboard/app/components/RuntimeHealth.tsx",
    "Dashboard/app/components/SessionInfo.tsx",  # SessionInfoPanel uses SessionClock, not SessionInfo
    "Dashboard/.eslintrc.json",
    "Dashboard/DASHBOARD_BUILD_PLAN.md",
    "Dashboard/image-hosts.config.mjs",
    "Dashboard/next.config.mjs",
]

removed_dirs = []
removed_files = []

for d in DIRS:
    p = ROOT / d
    if p.exists():
        shutil.rmtree(p)
        removed_dirs.append(str(p))
    else:
        print(f"SKIP (no dir): {p}")

for f in FILES + DASHBOARD_DEAD:
    p = ROOT / f
    if p.exists() and p.is_file():
        p.unlink()
        removed_files.append(str(p))
    else:
        print(f"SKIP (no file): {p}")

print("\n=== REMOVED DIRS ===")
for d in removed_dirs:
    print(f"  {d}")
print(f"\n=== REMOVED FILES ===")
for f in removed_files:
    print(f"  {f}")
print(f"\nTotal dirs removed: {len(removed_dirs)}")
print(f"Total files removed: {len(removed_files)}")
