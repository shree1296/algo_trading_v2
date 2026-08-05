"""Verify the full Portfolio & Performance backend/frontend wiring.

Checks:
1. Modified backend files compile.
2. dependencies.__all__ exposes get_portfolio_service.
3. application.py registers / starts / stops portfolio_service.
4. portfolio_router has all 11 widget endpoints (thin passthrough).
5. portfolio_service exposes the 10 read APIs.
6. runtime_debug exposes /debug/portfolio-runtime.
7. validation_models contains 10 portfolio API + 60+ ownership defs.
8. Frontend files reference the expected timeframe wiring.
"""

from __future__ import annotations

import hashlib
import importlib
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

MODIFIED_BACKEND = [
    "backend_v2/core/dependencies.py",
    "backend_v2/core/application.py",
    "backend_v2/api/portfolio_router.py",
    "backend_v2/api/portfolio_mapper.py",
    "backend_v2/api/routes/runtime_debug.py",
    "backend_v2/services/portfolio_service.py",
    "backend_v2/validation/validation_models.py",
]

FAILED: list[str] = []
PASSED: list[str] = []


def check(name: str, ok: bool, detail: str = "") -> None:
    if ok:
        PASSED.append(name)
        print(f"  [PASS] {name}" + (f" — {detail}" if detail else ""))
    else:
        FAILED.append(name)
        print(f"  [FAIL] {name}" + (f" — {detail}" if detail else ""))


print("=" * 72)
print("PORTFOLIO BACKEND WIRING VERIFICATION")
print("=" * 72)

# 1. Compile check
print("\n[1] Backend file compile check")
for rel in MODIFIED_BACKEND:
    path = ROOT / rel
    try:
        import py_compile

        py_compile.compile(str(path), doraise=True)
        check(f"compile {rel}", True)
    except Exception as exc:
        check(f"compile {rel}", False, str(exc))

# 2. dependencies __all__
print("\n[2] dependencies __all__")
try:
    deps = importlib.import_module("backend_v2.core.dependencies")
    check("get_portfolio_service in __all__", "get_portfolio_service" in deps.__all__)
    check("get_portfolio_service callable", callable(getattr(deps, "get_portfolio_service", None)))
except Exception as exc:
    check("dependencies import", False, str(exc))

# 3. application.py wiring
print("\n[3] application.py portfolio wiring")
app_src = (ROOT / "backend_v2/core/application.py").read_text(encoding="utf-8")
check("portfolio_service import", "from backend_v2.services.portfolio_service import portfolio_service" in app_src)
check("portfolio_service registry register", 'svc_registry.register("portfolio_service", portfolio_service)' in app_src)
check("portfolio_service.start() in lifespan", "portfolio_service.start()" in app_src)
check("portfolio_service.stop() in finally", "portfolio_service.stop()" in app_src)
check("portfolio_router included", 'app.include_router(portfolio_router, prefix="/api/v2")' in app_src)

# 4. Router endpoints
print("\n[4] portfolio_router endpoints")
router_src = (ROOT / "backend_v2/api/portfolio_router.py").read_text(encoding="utf-8")
endpoints = [
    '"/portfolio/summary"',
    '"/portfolio/open-positions"',
    '"/portfolio/closed-trades"',
    '"/portfolio/profit-loss"',
    '"/portfolio/capital"',
    '"/portfolio/drawdown"',
    '"/portfolio/performance"',
    '"/portfolio/equity-curve"',
    '"/portfolio/risk"',
    '"/portfolio/insights"',
    '"/portfolio"',
]
for ep in endpoints:
    check(f"endpoint {ep}", ep in router_src)
check("router depends on get_portfolio_service", "get_portfolio_service" in router_src)
check("equity-curve timeframe param", "timeframe" in router_src and "Query" in router_src)
# Router must NOT compute
for forbidden in ("win_rate =", "profit_factor = round", "net_delta = sum", "expected_eventbus"):
    check(f"no business logic in router ({forbidden.strip()})", forbidden not in router_src)

# 5. portfolio_service read APIs
print("\n[5] portfolio_service read APIs")
svc_src = (ROOT / "backend_v2/services/portfolio_service.py").read_text(encoding="utf-8")
read_apis = [
    "def get_summary",
    "def get_unified",
    "def get_open_positions",
    "def get_closed_trades",
    "def get_profit_loss",
    "def get_capital",
    "def get_drawdown",
    "def get_performance",
    "def get_equity_curve",
    "def get_risk",
    "def get_ai_insights",
    "def get_runtime",
]
for api in read_apis:
    check(f"service.{api[4:]}()", api in svc_src)
check("service subscribes to EventBus", "_EVENTS" in svc_src and "PORTFOLIO_SUMMARY_EVENT" in svc_src)
check("singleton exists", "portfolio_service = PortfolioService()" in svc_src)

# 6. runtime_debug endpoint
print("\n[6] runtime_debug /debug/portfolio-runtime")
debug_src = (ROOT / "backend_v2/api/routes/runtime_debug.py").read_text(encoding="utf-8")
check('/debug/portfolio-runtime route', '"/debug/portfolio-runtime"' in debug_src)
check("portfolio_service import in runtime_debug", "from backend_v2.services.portfolio_service import portfolio_service" in debug_src)
check("portfolio_runtime_debug uses get_runtime", "portfolio_service.get_runtime()" in debug_src)

# 7. validation_models
print("\n[7] validation_models portfolio defs")
vm_src = (ROOT / "backend_v2/validation/validation_models.py").read_text(encoding="utf-8")
for ep in ["/api/v2/portfolio/summary", "/api/v2/portfolio/open-positions", "/api/v2/portfolio/closed-trades",
           "/api/v2/portfolio/profit-loss", "/api/v2/portfolio/capital", "/api/v2/portfolio/drawdown",
           "/api/v2/portfolio/performance", "/api/v2/portfolio/equity-curve", "/api/v2/portfolio/risk",
           "/api/v2/portfolio/insights"]:
    check(f"API_DEFINITIONS {ep}", ep in vm_src)
widgets = ["PortfolioKPIBar", "OpenPositionsPanel", "PortfolioSummaryPanel", "ClosedTradesPanel",
           "PnLAnalyticsPanel", "CapitalAllocationPanel", "DrawdownPanel", "PerformanceMetricsPanel",
           "EquityCurvePanel", "RiskSummaryPanel", "PortfolioAIInsightsPanel"]
for w in widgets:
    check(f"OWNERSHIP_DEFINITIONS {w}", f'"{w}"' in vm_src)
count = vm_src.count('"widget":')
print(f"        (total ownership rows: {count})")
check("ownership rows >= 70", count >= 70, f"found {count}")

# 8. Frontend checks (static)
print("\n[8] Frontend equity-curve timeframe wiring")
api_ts = (ROOT / "frontend/src/portfolio/services/portfolioApi.ts").read_text(encoding="utf-8")
check("portfolioApi getEquityCurve(timeframe?: string)", "timeframe?: string" in api_ts)
hook_ts = (ROOT / "frontend/src/portfolio/hooks/useEquityCurve.ts").read_text(encoding="utf-8")
check("useEquityCurve accepts timeframe", "timeframe = \"1M\"" in hook_ts)
check("useEquityCurve useCallback fetcher", "useCallback" in hook_ts)
panel_tsx = (ROOT / "frontend/src/portfolio/components/EquityCurve/EquityCurvePanel.tsx").read_text(encoding="utf-8")
check("EquityCurvePanel passes timeframe", "useEquityCurve(timeframe)" in panel_tsx)
check("no client-side filtering", "points.filter" not in panel_tsx)

print("\n" + "=" * 72)
print(f"RESULT: {len(PASSED)} passed, {len(FAILED)} failed")
if FAILED:
    print("FAILED CHECKS:")
    for f in FAILED:
        print(f"  - {f}")
    sys.exit(1)
print("ALL CHECKS PASSED — Portfolio wiring is complete.")

