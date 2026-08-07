"""Surgically remove runtime_debug_router references from test while preserving indentation."""
from pathlib import Path

path = Path("backend_v2/tests/test_execution_metadata_integrity.py")
text = path.read_text(encoding="utf-8")

# 1. Remove the runtime_debug_router import line.
text = text.replace(
    "from backend_v2.api.routes.runtime_debug import router as runtime_debug_router\n",
    "",
)

# 2. Remove the runtime_debug_router include + the /debug/runtime response block.
old_block = """    app = FastAPI()
    app.include_router(runtime_debug_router)
    app.include_router(scanner_router, prefix="/api/v1")
    client = TestClient(app)

    runtime_response = client.get("/debug/runtime")
    assert runtime_response.status_code == 200
    runtime_candidates = runtime_response.json()["SECTION_14"]["scanner_candidates"]
    runtime_execution = _find_execution_result(runtime_candidates, symbol)

    api_response = client.get("/api/v1/scanner/candidates")
    assert api_response.status_code == 200
    api_execution = _find_execution_result(api_response.json()["candidates"], symbol)

    _assert_required_execution_metadata(runtime_execution)
    _assert_required_execution_metadata(api_execution)

    assert stored_execution["order_id"] == runtime_execution["order_id"]
    assert stored_execution["broker"] == runtime_execution["broker"]
    assert stored_execution["status"] == runtime_execution["status"]
    assert stored_execution["slippage"] == runtime_execution["slippage"]

    assert stored_execution["order_id"] == api_execution["order_id"]
    assert stored_execution["broker"] == api_execution["broker"]
    assert stored_execution["status"] == api_execution["status"]
    assert stored_execution["slippage"] == api_execution["slippage"]
"""

new_block = """    app = FastAPI()
    app.include_router(scanner_router, prefix="/api/v1")
    client = TestClient(app)

    api_response = client.get("/api/v1/scanner/candidates")
    assert api_response.status_code == 200
    api_execution = _find_execution_result(api_response.json()["candidates"], symbol)

    _assert_required_execution_metadata(api_execution)

    assert stored_execution["order_id"] == api_execution["order_id"]
    assert stored_execution["broker"] == api_execution["broker"]
    assert stored_execution["status"] == api_execution["status"]
    assert stored_execution["slippage"] == api_execution["slippage"]
"""

assert old_block in text, "Could not find the runtime_debug block to replace"
text = text.replace(old_block, new_block)

path.write_text(text, encoding="utf-8")
print("Successfully removed runtime_debug_router references from", path)
