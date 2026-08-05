"""Verify Market Intelligence wiring files compile and imports resolve."""
import importlib
import py_compile
import sys
import traceback

MODULES = [
    "backend_v2.core.contracts.market_breadth",
    "backend_v2.core.contracts.market_regime",
    "backend_v2.core.contracts.market_summary",
    "backend_v2.core.contracts",
    "backend_v2.market_intelligence.price_history_store",
    "backend_v2.market_intelligence.breadth_engine",
    "backend_v2.market_intelligence.breadth_manager",
    "backend_v2.market_intelligence.breadth_runtime",
    "backend_v2.market_intelligence.regime_engine",
    "backend_v2.market_intelligence.regime_manager",
    "backend_v2.market_intelligence.regime_runtime",
    "backend_v2.core.contracts.market_composite",
    "backend_v2.market_intelligence.composite_engine",
    "backend_v2.market_intelligence.composite_manager",
    "backend_v2.market_intelligence.composite_runtime",
    "backend_v2.services.market_intelligence_service",
    "backend_v2.api.market_intelligence_router",
    "backend_v2.core.application",
]

failures = []
for mod in MODULES:
    try:
        importlib.import_module(mod)
        print(f"OK   {mod}")
    except Exception as exc:
        failures.append((mod, exc))
        print(f"FAIL {mod}: {exc}")
        traceback.print_exc()

print()
if failures:
    print(f"RESULT: {len(failures)} module(s) failed")
    sys.exit(1)
print("RESULT: ALL MODULES IMPORTED SUCCESSFULLY")

