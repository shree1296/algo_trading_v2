"""Wire SectorRotationRuntime into application.py, service, router, mapper, debug."""

import ast
import os

APP_PATH = r"c:\Users\Romala\algo_trading_v2\backend_v2\core\application.py"
SVC_PATH = r"c:\Users\Romala\algo_trading_v2\backend_v2\services\market_intelligence_service.py"
RDR_PATH = r"c:\Users\Romala\algo_trading_v2\backend_v2\api\market_intelligence_router.py"
MPR_PATH = r"c:\Users\Romala\algo_trading_v2\backend_v2\api\market_intelligence_mapper.py"
RDPATH = r"c:\Users\Romala\algo_trading_v2\backend_v2\api\routes\runtime_debug.py"
CTR_PATH = r"c:\Users\Romala\algo_trading_v2\backend_v2\core\contracts\__init__.py"
VFY_PATH = r"c:\Users\Romala\algo_trading_v2\verify_mi_wiring.py"


def fix_application():
    with open(APP_PATH, "r") as f:
        content = f.read()

    # Add import
    old_import = "from backend_v2.market_intelligence.composite_runtime import composite_runtime"
    new_import = "from backend_v2.market_intelligence.composite_runtime import composite_runtime\nfrom backend_v2.market_intelligence.sector_rotation_runtime import sector_rotation_runtime"
    if old_import in content:
        content = content.replace(old_import, new_import)
        print("app: added import")
    else:
        print("app: WARNING - import section not found")

    # Add ServiceRegistry registration
    old_reg = '                svc_registry.register("composite_runtime", composite_runtime)'
    new_reg = '                svc_registry.register("composite_runtime", composite_runtime)\n                svc_registry.register("sector_rotation_runtime", sector_rotation_runtime)'
    if old_reg in content:
        content = content.replace(old_reg, new_reg)
        print("app: added service registry registration")
    else:
        print("app: WARNING - registry section not found")

    # Add start
    old_start = "        # Start CompositeRuntime — composite strength lifecycle\n        composite_runtime.start()"
    new_start = "        # Start CompositeRuntime — composite strength lifecycle\n        composite_runtime.start()\n        # Start SectorRotationRuntime — sector rotation lifecycle\n        sector_rotation_runtime.start()"
    if old_start in content:
        content = content.replace(old_start, new_start)
        print("app: added start()")
    else:
        print("app: WARNING - start section not found")

    # Add stop
    old_stop = "        composite_runtime.stop()\n        breadth_runtime.stop()"
    new_stop = "        composite_runtime.stop()\n        sector_rotation_runtime.stop()\n        breadth_runtime.stop()"
    if old_stop in content:
        content = content.replace(old_stop, new_stop)
        print("app: added stop()")
    else:
        print("app: WARNING - stop section not found")

    with open(APP_PATH, "w") as f:
        f.write(content)

    try:
        ast.parse(content)
        print("app: SYNTAX OK")
    except SyntaxError as e:
        print(f"app: SYNTAX ERROR at line {e.lineno}: {e.msg}")


def fix_service():
    with open(SVC_PATH, "r") as f:
        content = f.read()

    # Add SECTOR_ROTATION_UPDATED_EVENT to subscriptions
    old_events = '    "MARKET_COMPOSITE_UPDATED_EVENT",\n    "TICK_UPDATE_EVENT",'
    new_events = '    "MARKET_COMPOSITE_UPDATED_EVENT",\n    "SECTOR_ROTATION_UPDATED_EVENT",\n    "TICK_UPDATE_EVENT",'
    if old_events in content:
        content = content.replace(old_events, new_events)
        print("svc: added event subscription")
    else:
        print("svc: WARNING - events section not found")

    # Add _latest_sector_rotation to __init__
    old_init = "        self._latest_composite: dict[str, Any] | None = None\n        self._latest_summary: MarketSummarySnapshot | None = None"
    new_init = "        self._latest_composite: dict[str, Any] | None = None\n        self._latest_sector_rotation: dict[str, Any] | None = None\n        self._latest_summary: MarketSummarySnapshot | None = None"
    if old_init in content:
        content = content.replace(old_init, new_init)
        print("svc: added _latest_sector_rotation to __init__")
    else:
        print("svc: WARNING - init section not found")

    # Add sector rotation caching in _handle_event
    old_cache = "        # Cache regime snapshots from MarketRegimeEngine\n        if \"regime\" in payload and \"confidence\" in payload:"
    new_cache = "        # Cache sector rotation snapshots from SectorRotationEngine\n        if \"sectors\" in payload and \"sector_count\" in payload:\n            with self._lock:\n                self._latest_sector_rotation = payload\n\n        # Cache regime snapshots from MarketRegimeEngine\n        if \"regime\" in payload and \"confidence\" in payload:"
    if old_cache in content:
        content = content.replace(old_cache, new_cache)
        print("svc: added sector rotation caching")
    else:
        print("svc: WARNING - cache section not found")

    # Add get_sector_rotation method before get_runtime
    old_get_runtime = "    def get_runtime(self) -> dict[str, Any]:"
    new_get_runtime = "    def get_sector_rotation(self) -> dict[str, Any]:\n        \"\"\"Return the latest sector rotation snapshot from SectorRotationEngine.\"\"\"\n        with self._lock:\n            if self._latest_sector_rotation:\n                return dict(self._latest_sector_rotation)\n        return {}\n\n    def get_runtime(self) -> dict[str, Any]:"
    if old_get_runtime in content:
        content = content.replace(old_get_runtime, new_get_runtime)
        print("svc: added get_sector_rotation() method")
    else:
        print("svc: WARNING - get_runtime section not found")

    # Update get_runtime to include sector rotation status
    old_runtime = '                "has_composite": self._latest_composite is not None,'
    new_runtime = '                "has_composite": self._latest_composite is not None,\n                "has_sector_rotation": self._latest_sector_rotation is not None,'
    if old_runtime in content:
        content = content.replace(old_runtime, new_runtime)
        print("svc: updated get_runtime()")
    else:
        print("svc: WARNING - runtime section not found")

    with open(SVC_PATH, "w") as f:
        f.write(content)

    try:
        ast.parse(content)
        print("svc: SYNTAX OK")
    except SyntaxError as e:
        print(f"svc: SYNTAX ERROR at line {e.lineno}: {e.msg}")


def fix_router():
    with open(RDR_PATH, "r") as f:
        content = f.read()

    # Replace the stub sector-rotation endpoint
    old_endpoint = '@router.get("/market/sector-rotation")\nasync def market_sector_rotation(event_bus=Depends(get_event_bus)) -> dict[str, Any]:\n    """Sector Rotation — NOT IMPLEMENTED.\n\n    Gap: No SectorRotationEngine exists. Requires sector classification\n    data and a dedicated engine subscribing to tick data.\n    """\n    return {\n        "status": "NOT_IMPLEMENTED_RUNTIME",\n        "owner": None,\n        "missing_engine": "SectorRotationEngine",\n        "missing_event": "SECTOR_ROTATION_UPDATED_EVENT",\n        "missing_service": "MarketIntelligenceService",\n        "data": None,\n        "timestamp": datetime.now(timezone.utc).isoformat(),\n    }'
    
    new_endpoint = '@router.get("/market/sector-rotation")\nasync def market_sector_rotation(event_bus=Depends(get_event_bus)) -> dict[str, Any]:\n    """Sector Rotation — ranked sectors with momentum, strength, and status.\n\n    Single owner: SectorRotationEngine.\n    Ranks are assigned by the backend engine. Frontend must NOT re-rank.\n    """\n    try:\n        result = market_intelligence_service.get_sector_rotation()\n        if result:\n            return map_sector_rotation_response(result)\n        return {\n            "sectors": [],\n            "sectorCount": 0,\n            "timestamp": datetime.now(timezone.utc).isoformat(),\n            "warnings": ["SectorRotationEngine has not completed its first computation cycle"],\n        }\n    except Exception as exc:\n        logger.exception("Sector rotation failed")\n        return {\n            "sectors": [],\n            "sectorCount": 0,\n            "timestamp": datetime.now(timezone.utc).isoformat(),\n            "errors": [str(exc)],\n        }'

    if old_endpoint in content:
        content = content.replace(old_endpoint, new_endpoint)
        print("rdr: replaced sector rotation endpoint")
    else:
        print("rdr: WARNING - endpoint not found")
        # Check what's there
        import re
        match = re.search(r'@router.get\("/market/sector-rotation"\)(.+?)(?=@router\.get\("/market/money-flow"\)|\Z)', content, re.DOTALL)
        if match:
            found = match.group(0)[:200]
            print(f"rdr: Found content near sector-rotation: {repr(found)}")

    with open(RDR_PATH, "w") as f:
        f.write(content)

    try:
        ast.parse(content)
        print("rdr: SYNTAX OK")
    except SyntaxError as e:
        print(f"rdr: SYNTAX ERROR at line {e.lineno}: {e.msg}")


def fix_mapper():
    with open(MPR_PATH, "r") as f:
        content = f.read()

    # Add sector rotation mapper function
    old_end = "def map_regime_response(regime: dict[str, Any]) -> dict[str, Any]:"
    new_end = "def map_regime_response(regime: dict[str, Any]) -> dict[str, Any]:\n    \"\"\"Map the /market/regime response to camelCase API contract.\"\"\"\n    return map_dict(regime)\n\n\ndef map_sector_rotation_response(sector_rotation: dict[str, Any]) -> dict[str, Any]:\n    \"\"\"Map the /market/sector-rotation response to camelCase API contract.\n\n    SectorRotationEngine produces snake_case keys (sector_count, today_return, etc.).\n    Frontend expects camelCase (sectorCount, todayReturn, etc.).\n    \"\"\"\n    return map_dict(sector_rotation)"
    if old_end in content:
        content = content.replace(old_end, new_end)
        print("mpr: added sector rotation mapper")
    else:
        print("mpr: WARNING - end not found")

    with open(MPR_PATH, "w") as f:
        f.write(content)

    try:
        ast.parse(content)
        print("mpr: SYNTAX OK")
    except SyntaxError as e:
        print(f"mpr: SYNTAX ERROR at line {e.lineno}: {e.msg}")


def fix_router_import():
    with open(RDR_PATH, "r") as f:
        content = f.read()

    # Add map_sector_rotation_response to imports
    old_import = "from backend_v2.api.market_intelligence_mapper import map_summary_response, map_breadth_response, map_regime_response"
    new_import = "from backend_v2.api.market_intelligence_mapper import map_summary_response, map_breadth_response, map_regime_response, map_sector_rotation_response"
    if old_import in content:
        content = content.replace(old_import, new_import)
        print("rdr: updated mapper import")
    else:
        print("rdr: WARNING - import not found")

    with open(RDR_PATH, "w") as f:
        f.write(content)

    try:
        ast.parse(content)
        print("rdr: import SYNTAX OK")
    except SyntaxError as e:
        print(f"rdr: import SYNTAX ERROR at line {e.lineno}: {e.msg}")


def fix_contracts_init():
    with open(CTR_PATH, "r") as f:
        content = f.read()

    # Add export
    old_export = "from backend_v2.core.contracts.market_composite import CompositeStrengthSnapshot"
    new_export = "from backend_v2.core.contracts.market_composite import CompositeStrengthSnapshot\nfrom backend_v2.core.contracts.market_sector_rotation import SectorRotationSnapshot, SectorRotationItem"
    if old_export in content:
        content = content.replace(old_export, new_export)
        print("ctr: added sector rotation exports")
    else:
        # Try to find the end
        lines = content.split("\n")
        if "CompositeStrengthSnapshot" in content:
            # Append after the last import
            for i, line in enumerate(lines):
                if "CompositeStrengthSnapshot" in line:
                    lines.insert(i + 1, "from backend_v2.core.contracts.market_sector_rotation import SectorRotationSnapshot, SectorRotationItem")
                    break
            content = "\n".join(lines)
            print("ctr: appended sector rotation exports")
        else:
            print("ctr: WARNING - could not find insertion point")

    with open(CTR_PATH, "w") as f:
        f.write(content)

    try:
        ast.parse(content)
        print("ctr: SYNTAX OK")
    except SyntaxError as e:
        print(f"ctr: SYNTAX ERROR at line {e.lineno}: {e.msg}")


def fix_verify():
    with open(VFY_PATH, "r") as f:
        content = f.read()

    # Add sector rotation modules
    old_modules = '    "backend_v2.market_intelligence.composite_runtime",'
    new_modules = '    "backend_v2.market_intelligence.composite_runtime",\n    "backend_v2.core.contracts.market_sector_rotation",\n    "backend_v2.market_intelligence.sector_registry",\n    "backend_v2.market_intelligence.sector_rotation_engine",\n    "backend_v2.market_intelligence.sector_rotation_manager",\n    "backend_v2.market_intelligence.sector_rotation_runtime",'
    if old_modules in content:
        content = content.replace(old_modules, new_modules)
        print("vfy: added sector rotation modules")
    else:
        print("vfy: WARNING - modules section not found")

    with open(VFY_PATH, "w") as f:
        f.write(content)

    # Don't parse verify since it's not a module
    print("vfy: updated")


def fix_runtime_debug():
    with open(RDPATH, "r") as f:
        content = f.read()

    # Add import
    old_import = "from backend_v2.market_intelligence.composite_runtime import composite_runtime"
    new_import = "from backend_v2.market_intelligence.composite_runtime import composite_runtime\nfrom backend_v2.market_intelligence.sector_rotation_runtime import sector_rotation_runtime"
    if old_import in content:
        content = content.replace(old_import, new_import)
        print("rdebug: added import")
    else:
        print("rdebug: WARNING - import not found")

    # Add endpoint before composite-runtime
    old_composite_endpoint = '@router.get("/debug/composite-runtime")'
    new_sector_endpoint = '@router.get("/debug/sector-rotation-runtime")\ndef sector_rotation_runtime_debug() -> dict[str, Any]:\n    """Return the SectorRotationEngine runtime certification snapshot."""\n    try:\n        runtime = sector_rotation_runtime.get_runtime()\n    except Exception as exc:\n        runtime = {"initialized": False, "error": str(exc)}\n    return runtime\n\n\n@router.get("/debug/composite-runtime")'
    if old_composite_endpoint in content:
        content = content.replace(old_composite_endpoint, new_sector_endpoint)
        print("rdebug: added sector rotation debug endpoint")
    else:
        print("rdebug: WARNING - composite endpoint not found")

    with open(RDPATH, "w") as f:
        f.write(content)

    try:
        ast.parse(content)
        print("rdebug: SYNTAX OK")
    except SyntaxError as e:
        print(f"rdebug: SYNTAX ERROR at line {e.lineno}: {e.msg}")


if __name__ == "__main__":
    fix_application()
    fix_service()
    fix_mapper()
    fix_router_import()
    fix_router()
    fix_contracts_init()
    fix_runtime_debug()
    fix_verify()
    print("\n=== ALL FIXES APPLIED ===")
