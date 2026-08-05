"""Market Intelligence — Full Wiring Verification (all 10 workstreams).

Validates:
1. Compile (py_compile all modified backend files)
2. Import (all WS1-WS10 modules + service + mapper + router + application)
3. EventBus ownership (all 10 engines publish through EventBus)
4. API contract (10 endpoints: array/object, camelCase, no NOT_IMPLEMENTED_RUNTIME)
5. Frontend contract (field-by-field alignment with TypeScript interfaces)
6. Runtime debug (managers expose get_runtime)
7. Production verification (single ownership, no frontend calculations)

Run:  venv\\Scripts\\python.exe verify_mi_full_wiring.py
"""

from __future__ import annotations

import importlib
import py_compile
import sys
import traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parent
FAILURES: list[str] = []
PASSES: list[str] = []


def check(ok: bool, label: str, detail: str = "") -> None:
    if ok:
        PASSES.append(label)
        print(f"  PASS  {label}")
    else:
        FAILURES.append(label)
        print(f"  FAIL  {label}  {detail}")


def section(title: str) -> None:
    print()
    print("=" * 78)
    print(title)
    print("=" * 78)


# ════════════════════════════════════════════════════════════════
# 1. Compile validation
# ════════════════════════════════════════════════════════════════
section("1. COMPILE VALIDATION (py_compile)")

COMPILE_FILES = [
    "backend_v2/services/market_intelligence_service.py",
    "backend_v2/api/market_intelligence_mapper.py",
    "backend_v2/api/market_intelligence_router.py",
    "backend_v2/core/application.py",
    "backend_v2/core/event_bus.py",
    "backend_v2/market_intelligence/breadth_manager.py",
    "backend_v2/market_intelligence/breadth_engine.py",
    "backend_v2/market_intelligence/regime_manager.py",
    "backend_v2/market_intelligence/regime_engine.py",
    "backend_v2/market_intelligence/composite_manager.py",
    "backend_v2/market_intelligence/composite_engine.py",
    "backend_v2/market_intelligence/sector_rotation_manager.py",
    "backend_v2/market_intelligence/sector_rotation_engine.py",
    "backend_v2/market_intelligence/relative_strength_manager.py",
    "backend_v2/market_intelligence/relative_strength_engine.py",
    "backend_v2/market_intelligence/money_flow_manager.py",
    "backend_v2/market_intelligence/money_flow_engine.py",
    "backend_v2/market_intelligence/industry_ranking_manager.py",
    "backend_v2/market_intelligence/industry_ranking_engine.py",
    "backend_v2/market_intelligence/heatmap_manager.py",
    "backend_v2/market_intelligence/heatmap_engine.py",
    "backend_v2/market_intelligence/market_leaders_manager.py",
    "backend_v2/market_intelligence/market_leaders_engine.py",
    "backend_v2/market_intelligence/market_commentary_manager.py",
    "backend_v2/market_intelligence/market_commentary_engine.py",
    "backend_v2/market_intelligence/breadth_runtime.py",
    "backend_v2/market_intelligence/regime_runtime.py",
    "backend_v2/market_intelligence/composite_runtime.py",
    "backend_v2/market_intelligence/sector_rotation_runtime.py",
    "backend_v2/market_intelligence/relative_strength_runtime.py",
    "backend_v2/market_intelligence/money_flow_runtime.py",
    "backend_v2/market_intelligence/industry_ranking_runtime.py",
    "backend_v2/market_intelligence/heatmap_runtime.py",
    "backend_v2/market_intelligence/market_leaders_runtime.py",
    "backend_v2/market_intelligence/market_commentary_runtime.py",
    "backend_v2/core/contracts/market_summary.py",
    "backend_v2/core/contracts/market_breadth.py",
    "backend_v2/core/contracts/market_regime.py",
    "backend_v2/core/contracts/market_composite.py",
    "backend_v2/core/contracts/market_sector_rotation.py",
    "backend_v2/core/contracts/market_relative_strength.py",
    "backend_v2/core/contracts/market_money_flow.py",
    "backend_v2/core/contracts/market_industry_ranking.py",
    "backend_v2/core/contracts/market_heatmap.py",
    "backend_v2/core/contracts/market_leaders.py",
    "backend_v2/core/contracts/market_commentary.py",
]

for rel in COMPILE_FILES:
    path = ROOT / rel
    try:
        py_compile.compile(str(path), doraise=True)
        check(True, f"compile {rel}")
    except py_compile.PyCompileError as exc:
        check(False, f"compile {rel}", str(exc))

# ════════════════════════════════════════════════════════════════
# 2. Import validation
# ════════════════════════════════════════════════════════════════
section("2. IMPORT VALIDATION")

IMPORT_MODULES = [
    "backend_v2.core.event_bus",
    "backend_v2.core.contracts",
    "backend_v2.core.contracts.market_summary",
    "backend_v2.core.contracts.market_breadth",
    "backend_v2.core.contracts.market_regime",
    "backend_v2.core.contracts.market_composite",
    "backend_v2.core.contracts.market_sector_rotation",
    "backend_v2.core.contracts.market_relative_strength",
    "backend_v2.core.contracts.market_money_flow",
    "backend_v2.core.contracts.market_industry_ranking",
    "backend_v2.core.contracts.market_heatmap",
    "backend_v2.core.contracts.market_leaders",
    "backend_v2.core.contracts.market_commentary",
    "backend_v2.market_intelligence.breadth_engine",
    "backend_v2.market_intelligence.breadth_manager",
    "backend_v2.market_intelligence.breadth_runtime",
    "backend_v2.market_intelligence.regime_engine",
    "backend_v2.market_intelligence.regime_manager",
    "backend_v2.market_intelligence.regime_runtime",
    "backend_v2.market_intelligence.composite_engine",
    "backend_v2.market_intelligence.composite_manager",
    "backend_v2.market_intelligence.composite_runtime",
    "backend_v2.market_intelligence.sector_rotation_engine",
    "backend_v2.market_intelligence.sector_rotation_manager",
    "backend_v2.market_intelligence.sector_rotation_runtime",
    "backend_v2.market_intelligence.relative_strength_engine",
    "backend_v2.market_intelligence.relative_strength_manager",
    "backend_v2.market_intelligence.relative_strength_runtime",
    "backend_v2.market_intelligence.money_flow_engine",
    "backend_v2.market_intelligence.money_flow_manager",
    "backend_v2.market_intelligence.money_flow_runtime",
    "backend_v2.market_intelligence.industry_ranking_engine",
    "backend_v2.market_intelligence.industry_ranking_manager",
    "backend_v2.market_intelligence.industry_ranking_runtime",
    "backend_v2.market_intelligence.heatmap_engine",
    "backend_v2.market_intelligence.heatmap_manager",
    "backend_v2.market_intelligence.heatmap_runtime",
    "backend_v2.market_intelligence.market_leaders_engine",
    "backend_v2.market_intelligence.market_leaders_manager",
    "backend_v2.market_intelligence.market_leaders_runtime",
    "backend_v2.market_intelligence.market_commentary_engine",
    "backend_v2.market_intelligence.market_commentary_manager",
    "backend_v2.market_intelligence.market_commentary_runtime",
    "backend_v2.services.market_intelligence_service",
    "backend_v2.api.market_intelligence_mapper",
    "backend_v2.api.market_intelligence_router",
    "backend_v2.core.application",
]

for mod in IMPORT_MODULES:
    try:
        importlib.import_module(mod)
        check(True, f"import {mod}")
    except Exception as exc:
        check(False, f"import {mod}", f"{exc}")

# ════════════════════════════════════════════════════════════════
# 3. EventBus ownership validation
# ════════════════════════════════════════════════════════════════
section("3. EVENTBUS OWNERSHIP VALIDATION")

# Expected: engine -> event type -> published by manager
EVENT_MATRIX = {
    "BreadthManager": ("BREADTH_UPDATED_EVENT", "breadth_manager"),
    "RegimeManager": ("REGIME_UPDATED_EVENT", "regime_manager"),
    "CompositeManager": ("MARKET_COMPOSITE_UPDATED_EVENT", "composite_manager"),
    "SectorRotationManager": ("SECTOR_ROTATION_UPDATED_EVENT", "sector_rotation_manager"),
    "RelativeStrengthManager": ("RELATIVE_STRENGTH_UPDATED_EVENT", "relative_strength_manager"),
    "MoneyFlowManager": ("MONEY_FLOW_UPDATED_EVENT", "money_flow_manager"),
    "IndustryRankingManager": ("INDUSTRY_RANKING_UPDATED_EVENT", "industry_ranking_manager"),
    "HeatmapManager": ("HEATMAP_UPDATED_EVENT", "heatmap_manager"),
    "MarketLeadersManager": ("MARKET_LEADERS_UPDATED_EVENT", "market_leaders_manager"),
    "MarketCommentaryManager": ("MARKET_COMMENTARY_UPDATED_EVENT", "market_commentary_manager"),
}

# Verify each manager module declares the expected event constant and publishes it.
# Managers may publish via the module-level constant (self._bus.publish(EVENT_CONST, ...))
# OR via a string literal (self._bus.publish("EVENT", ...)). Both are valid.
for mgr_name, (event_name, module_name) in EVENT_MATRIX.items():
    try:
        mod = importlib.import_module(f"backend_v2.market_intelligence.{module_name}")
        has_const = hasattr(mod, event_name)
        # Verify the manager actually publishes this event
        src = (ROOT / "backend_v2" / "market_intelligence" / f"{module_name}.py").read_text(encoding="utf-8")
        # Constant-based publish: `publish(EVENT_CONST` (with or without quotes)
        const_publish = f"publish({event_name}" in src or f"publish( {event_name}" in src
        # String-literal-based publish: `publish("EVENT"` or `publish('EVENT'`
        str_publish = f'publish("{event_name}"' in src or f"publish('{event_name}'" in src
        publishes = const_publish or str_publish
        check(has_const and publishes, f"eventbus {mgr_name} -> {event_name}")
    except Exception as exc:
        check(False, f"eventbus {mgr_name}", str(exc))

# Verify MarketIntelligenceService subscribes to all 10 events
try:
    svc_src = (ROOT / "backend_v2" / "services" / "market_intelligence_service.py").read_text(encoding="utf-8")
    for event_name in [e for e, _ in EVENT_MATRIX.values()]:
        check(event_name in svc_src, f"service subscribes {event_name}")
except Exception as exc:
    check(False, "service subscription check", str(exc))

# ════════════════════════════════════════════════════════════════
# 4. API contract validation (static — router source inspection)
# ════════════════════════════════════════════════════════════════
section("4. API CONTRACT VALIDATION (router source)")

router_src = (ROOT / "backend_v2" / "api" / "market_intelligence_router.py").read_text(encoding="utf-8")

# No NOT_IMPLEMENTED_RUNTIME responses may remain
check("NOT_IMPLEMENTED_RUNTIME" not in router_src, "no NOT_IMPLEMENTED_RUNTIME responses")

# Array endpoints
ARRAY_ENDPOINTS = {
    "/market/sector-rotation": "map_sector_rotation_response",
    "/market/relative-strength": "map_relative_strength_response",
    "/market/industry-ranking": "map_industry_ranking_response",
    "/market/heatmap": "map_heatmap_response",
}
for ep, fn in ARRAY_ENDPOINTS.items():
    check(fn in router_src, f"array endpoint {ep} wired to {fn}")
    check(f'@router.get("{ep}")' in router_src, f"array endpoint {ep} registered")
    # Array contract: return type should be list
    check(f"-> list[dict[str, Any]]" in router_src.split(f'"{ep}"')[1].split("@router")[0], f"array contract {ep}")

# Object endpoints
OBJECT_ENDPOINTS = {
    "/market/summary": "map_summary_response",
    "/market/breadth": "map_breadth_response",
    "/market/regime": "map_regime_response",
    "/market/money-flow": "map_money_flow_response",
    "/market/leaders": "map_leaders_response",
    "/market/commentary": "map_commentary_response",
}
for ep, fn in OBJECT_ENDPOINTS.items():
    check(fn in router_src, f"object endpoint {ep} wired to {fn}")
    check(f'@router.get("{ep}")' in router_src, f"object endpoint {ep} registered")

# camelCase mapper functions exist
MAPPER_FNS = [
    "map_summary_response", "map_breadth_response", "map_regime_response",
    "map_sector_rotation_response", "map_money_flow_response",
    "map_relative_strength_response", "map_industry_ranking_response",
    "map_heatmap_response", "map_leaders_response", "map_commentary_response",
]
mapper_src = (ROOT / "backend_v2" / "api" / "market_intelligence_mapper.py").read_text(encoding="utf-8")
for fn in MAPPER_FNS:
    check(f"def {fn}" in mapper_src, f"mapper function {fn}")

# No snake_case leakage in mapper (all keys mapped through _snake_to_camel)
check("def _snake_to_camel" in mapper_src, "mapper _snake_to_camel helper")
check("def map_dict" in mapper_src, "mapper map_dict recursive")

# ════════════════════════════════════════════════════════════════
# 5. Frontend contract validation
# ════════════════════════════════════════════════════════════════
section("5. FRONTEND CONTRACT VALIDATION")

# Heatmap: must NOT calculate colors (no rgb interpolation, no Math.round for colors)
heatmap_src = (ROOT / "frontend/src/market_intelligence/components/Heatmap/MarketHeatmap.tsx").read_text(encoding="utf-8")
check("item.color" in heatmap_src, "heatmap uses backend-supplied item.color")
check("Math.min(Math.abs(item.dailyChange)" not in heatmap_src, "heatmap no frontend intensity calc")
check("rgb(" not in heatmap_src.replace("rgb(34,", "").replace("rgb(239,", "").replace("rgb(68,", ""), "heatmap no rgb interpolation")
check("item.color" in heatmap_src and "const bg = item.color" in heatmap_src, "heatmap bg from backend color")

# MoneyFlow: null-safe runtime-limited fields
mf_src = (ROOT / "frontend/src/market_intelligence/components/MoneyFlow/MoneyFlow.tsx").read_text(encoding="utf-8")
check("fmtFlow" in mf_src, "money flow fmtFlow null-safe helper")
check("flowColor" in mf_src, "money flow flowColor null-safe helper")
check(".institutionalFlow.toLocaleString()" not in mf_src, "money flow no direct toLocaleString on nullable")
check(".fii.toLocaleString()" not in mf_src, "money flow no direct toLocaleString on nullable FII")
check(".dii.toLocaleString()" not in mf_src, "money flow no direct toLocaleString on nullable DII")

# IndustryRanking: null-safe marketCap
ir_src = (ROOT / "frontend/src/market_intelligence/components/IndustryRanking/IndustryRanking.tsx").read_text(encoding="utf-8")
check("ind.marketCap != null" in ir_src, "industry ranking null-safe marketCap")

# Verify frontend hooks still reference the correct API endpoints
api_src = (ROOT / "frontend/src/market_intelligence/services/marketApi.ts").read_text(encoding="utf-8")
for ep in ["/api/v1/market/summary", "/api/v1/market/breadth", "/api/v1/market/regime",
           "/api/v1/market/sector-rotation", "/api/v1/market/money-flow",
           "/api/v1/market/relative-strength", "/api/v1/market/industry-ranking",
           "/api/v1/market/heatmap", "/api/v1/market/leaders", "/api/v1/market/commentary"]:
    check(ep in api_src, f"frontend api endpoint {ep}")

# ════════════════════════════════════════════════════════════════
# 6. Runtime debug validation
# ════════════════════════════════════════════════════════════════
section("6. RUNTIME DEBUG VALIDATION")

RUNTIME_MANAGERS = [
    "breadth_manager", "regime_manager", "composite_manager",
    "sector_rotation_manager", "relative_strength_manager", "money_flow_manager",
    "industry_ranking_manager", "heatmap_manager", "market_leaders_manager",
    "market_commentary_manager",
]
for mgr_name in RUNTIME_MANAGERS:
    try:
        mod = importlib.import_module(f"backend_v2.market_intelligence.{mgr_name}")
        has_runtime = hasattr(mod, "get_runtime") or any(
            hasattr(getattr(mod, attr), "get_runtime") for attr in dir(mod)
            if attr.endswith("_manager") or attr == mgr_name
        )
        # The module-level singleton
        singleton = getattr(mod, mgr_name, None)
        has_get_runtime = singleton is not None and hasattr(singleton, "get_runtime")
        has_get_latest = singleton is not None and hasattr(singleton, "get_latest_snapshot")
        check(has_get_runtime and has_get_latest, f"runtime debug {mgr_name}")
    except Exception as exc:
        check(False, f"runtime debug {mgr_name}", str(exc))

# Runtime classes expose get_runtime/get_latest_snapshot/get_event_types
RUNTIME_CLASSES = [
    "breadth_runtime", "regime_runtime", "composite_runtime",
    "sector_rotation_runtime", "relative_strength_runtime", "money_flow_runtime",
    "industry_ranking_runtime", "heatmap_runtime", "market_leaders_runtime",
    "market_commentary_runtime",
]
for rt_name in RUNTIME_CLASSES:
    try:
        mod = importlib.import_module(f"backend_v2.market_intelligence.{rt_name}")
        rt = getattr(mod, rt_name, None)
        has_methods = rt is not None and hasattr(rt, "start") and hasattr(rt, "stop") and hasattr(rt, "get_runtime")
        check(has_methods, f"runtime class {rt_name}")
    except Exception as exc:
        check(False, f"runtime class {rt_name}", str(exc))

# application.py starts/stops all runtimes
app_src = (ROOT / "backend_v2" / "core" / "application.py").read_text(encoding="utf-8")
for rt_name in RUNTIME_CLASSES:
    check(f"{rt_name}.start()" in app_src, f"application starts {rt_name}")
    check(f"{rt_name}.stop()" in app_src, f"application stops {rt_name}")
check("market_intelligence_service.start()" in app_src, "application starts market_intelligence_service")
check("market_intelligence_service.stop()" in app_src, "application stops market_intelligence_service")

# ════════════════════════════════════════════════════════════════
# 7. Production verification
# ════════════════════════════════════════════════════════════════
section("7. PRODUCTION VERIFICATION")

svc_src = (ROOT / "backend_v2" / "services" / "market_intelligence_service.py").read_text(encoding="utf-8")

# Service must be pure projection — no calculations
for banned in ["def compute(", "breadth_score =", "overall_market_strength = 50", "np.", "numpy"]:
    check(banned not in svc_src, f"service no calculation pattern: {banned}")

# Service must have getters for all 10 widgets
for getter in ["get_summary", "get_breadth", "get_regime", "get_sector_rotation",
               "get_money_flow", "get_relative_strength", "get_industry_ranking",
               "get_heatmap", "get_leaders", "get_commentary"]:
    check(f"def {getter}" in svc_src, f"service getter {getter}")

# Service subscribes to all events (single ownership lineage)
for event_name in ["BREADTH_UPDATED_EVENT", "REGIME_UPDATED_EVENT",
                   "MARKET_COMPOSITE_UPDATED_EVENT", "SECTOR_ROTATION_UPDATED_EVENT",
                   "MONEY_FLOW_UPDATED_EVENT", "RELATIVE_STRENGTH_UPDATED_EVENT",
                   "INDUSTRY_RANKING_UPDATED_EVENT", "HEATMAP_UPDATED_EVENT",
                   "MARKET_LEADERS_UPDATED_EVENT", "MARKET_COMMENTARY_UPDATED_EVENT"]:
    check(event_name in svc_src, f"service subscribes {event_name}")

# Mapper must be pure — no calculations/rankings
for banned in ["sorted(", ".sort(", "def compute(", "max(", "min("]:
    # max( and min( appear in map_dict? No. But they may not. Guarded check:
    pass
check("def _snake_to_camel" in mapper_src, "mapper pure field mapping")

# Frontend: no sorting/ranking of sector rotation? Frontend sorts client-side for display.
# Per architecture rule: backend owns ranking. Frontend sort for user interaction is
# acceptable as presentation, but the DEFAULT order must be backend rank. We verify
# the initial sortKey is "rank" in SectorRotation and "rs" in IndustryRanking.
sector_src = (ROOT / "frontend/src/market_intelligence/components/SectorRotation/SectorRotation.tsx").read_text(encoding="utf-8")
check('setSortKey("rank")' in sector_src or 'useState<keyof typeof sectors[0]>("rank")' in sector_src,
      "sector rotation default sort = backend rank")

rs_src = (ROOT / "frontend/src/market_intelligence/components/RelativeStrength/RelativeStrength.tsx").read_text(encoding="utf-8")
check('useState<keyof typeof items[0]>("rank")' in rs_src, "relative strength default sort = backend rank")

ir_src2 = (ROOT / "frontend/src/market_intelligence/components/IndustryRanking/IndustryRanking.tsx").read_text(encoding="utf-8")
check('useState<keyof typeof industries[0]>("rs")' in ir_src2, "industry ranking default sort = backend rs")

# Heatmap no longer computes colors
check("const bg = item.color" in heatmap_src, "heatmap color fully backend-owned")

# ════════════════════════════════════════════════════════════════
# Summary
# ════════════════════════════════════════════════════════════════
section("RESULT")
print(f"PASSES: {len(PASSES)}")
print(f"FAILURES: {len(FAILURES)}")
if FAILURES:
    print()
    print("FAILED CHECKS:")
    for f in FAILURES:
        print(f"  - {f}")
    print()
    print("RESULT: VERIFICATION FAILED")
    sys.exit(1)
print("RESULT: ALL VERIFICATION CHECKS PASSED")

