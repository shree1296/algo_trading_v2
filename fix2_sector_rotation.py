"""Fix encoding and remaining wiring issues for SectorRotation."""

import ast
import os

APP_PATH = r"c:\Users\Romala\algo_trading_v2\backend_v2\core\application.py"
RDR_PATH = r"c:\Users\Romala\algo_trading_v2\backend_v2\api\market_intelligence_router.py"
RDPATH = r"c:\Users\Romala\algo_trading_v2\backend_v2\api\routes\runtime_debug.py"


def fix_application():
    with open(APP_PATH, "r", encoding="utf-8") as f:
        content = f.read()

    # The start section might have a different format. Let's find the composite start line
    # Try to find the exact composite_runtime.start() line
    old_start = "        # Start CompositeRuntime — composite strength lifecycle\n        composite_runtime.start()"
    new_start = "        # Start CompositeRuntime — composite strength lifecycle\n        composite_runtime.start()\n        # Start SectorRotationRuntime — sector rotation lifecycle\n        sector_rotation_runtime.start()"
    if old_start in content:
        content = content.replace(old_start, new_start)
        print("app: added start()")
    else:
        # Try alternative pattern
        import re
        # Find composite_runtime.start() line
        match = re.search(r'^(\s+)composite_runtime\.start\(\)', content, re.MULTILINE)
        if match:
            indent = match.group(1)
            old_line = f"{indent}composite_runtime.start()"
            new_lines = f"{indent}composite_runtime.start()\n{indent}# Start SectorRotationRuntime — sector rotation lifecycle\n{indent}sector_rotation_runtime.start()"
            content = content.replace(old_line, new_lines)
            print("app: added start() (regex)")
        else:
            print("app: WARNING - start section not found")

    with open(APP_PATH, "w", encoding="utf-8") as f:
        f.write(content)

    try:
        ast.parse(content)
        print("app: SYNTAX OK")
    except SyntaxError as e:
        print(f"app: SYNTAX ERROR at line {e.lineno}: {e.msg}")


def fix_router():
    with open(RDR_PATH, "r", encoding="utf-8") as f:
        content = f.read()

    # Update mapper import
    old_import = "from backend_v2.api.market_intelligence_mapper import map_summary_response, map_breadth_response, map_regime_response"
    new_import = "from backend_v2.api.market_intelligence_mapper import map_summary_response, map_breadth_response, map_regime_response, map_sector_rotation_response"
    if old_import in content:
        content = content.replace(old_import, new_import)
        print("rdr: updated mapper import")
    else:
        print("rdr: WARNING - import not found, checking...")
        # Check what we have
        import re
        match = re.search(r'from backend_v2\.api\.market_intelligence_mapper import', content)
        if match:
            end = content.find('\n', match.end())
            print(f"rdr: Found import: {content[match.start():end]}")

    # Replace the stub sector-rotation endpoint
    import re
    pattern = r'@router\.get\("/market/sector-rotation"\)(.*?)(?=@router\.get\("/market/money-flow"\)|\Z)'
    match = re.search(pattern, content, re.DOTALL)
    if match:
        old_endpoint = match.group(0)
        new_endpoint = '@router.get("/market/sector-rotation")\nasync def market_sector_rotation(event_bus=Depends(get_event_bus)) -> dict[str, Any]:\n    """Sector Rotation — ranked sectors with momentum, strength, and status.\n\n    Single owner: SectorRotationEngine.\n    Ranks are assigned by the backend engine. Frontend must NOT re-rank.\n    """\n    try:\n        result = market_intelligence_service.get_sector_rotation()\n        if result.get("sectors"):\n            return map_sector_rotation_response(result)\n        return {\n            "sectors": [],\n            "sectorCount": 0,\n            "timestamp": datetime.now(timezone.utc).isoformat(),\n        }\n    except Exception as exc:\n        logger.exception("Sector rotation failed")\n        return {\n            "sectors": [],\n            "sectorCount": 0,\n            "timestamp": datetime.now(timezone.utc).isoformat(),\n            "errors": [str(exc)],\n        }\n\n\n@router.get("/market/money-flow")'
        content = content.replace(old_endpoint, new_endpoint)
        print("rdr: replaced sector rotation endpoint")
    else:
        print("rdr: WARNING - endpoint pattern not found")

    with open(RDR_PATH, "w", encoding="utf-8") as f:
        f.write(content)

    try:
        ast.parse(content)
        print("rdr: SYNTAX OK")
    except SyntaxError as e:
        print(f"rdr: SYNTAX ERROR at line {e.lineno}: {e.msg}")


def fix_runtime_debug():
    with open(RDPATH, "r", encoding="utf-8") as f:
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
    old_composite = '@router.get("/debug/composite-runtime")'
    new_sector = '@router.get("/debug/sector-rotation-runtime")\ndef sector_rotation_runtime_debug() -> dict[str, Any]:\n    """Return the SectorRotationEngine runtime certification snapshot."""\n    try:\n        runtime = sector_rotation_runtime.get_runtime()\n    except Exception as exc:\n        runtime = {"initialized": False, "error": str(exc)}\n    return runtime\n\n\n@router.get("/debug/composite-runtime")'
    if old_composite in content:
        content = content.replace(old_composite, new_sector)
        print("rdebug: added sector rotation debug endpoint")
    else:
        print("rdebug: WARNING - composite endpoint not found")

    with open(RDPATH, "w", encoding="utf-8") as f:
        f.write(content)

    try:
        ast.parse(content)
        print("rdebug: SYNTAX OK")
    except SyntaxError as e:
        print(f"rdebug: SYNTAX ERROR at line {e.lineno}: {e.msg}")


if __name__ == "__main__":
    fix_application()
    fix_router()
    fix_runtime_debug()
    print("\n=== DONE ===")
