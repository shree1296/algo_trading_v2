# Opportunities Production Certification

## Status
Implementation is complete and the new runtime/debug certification surface is now wired and verified.

## What was certified
- Opportunities runtime debug endpoint: `/debug/opportunities-runtime`
- Opportunities API routes: `/api/v1/opportunities`, `/api/v1/opportunities/summary`, `/api/v1/opportunities/{id}`, `/api/v1/opportunities/{id}/risk`, `/api/v1/opportunities/{id}/technical`, `/api/v1/opportunities/{id}/history`, `/api/v1/opportunities/{id}/execution`
- Session-state tracking for `MARKET_OPEN` / `MARKET_CLOSE`
- Projection lineage tracking via `trace_id`, event, stage, and recent opportunity snapshots

## Verification evidence
- Regression test: `backend_v2/tests/test_opportunities_runtime_debug.py`
- Verified with:
  - `./venv/Scripts/python.exe -m pytest backend_v2/tests/test_opportunities_runtime_debug.py -q`
  - App-level route verification through `TestClient` for the live FastAPI application

## Notes
- This certification is code-level and runtime-surface based.
- Live market feed certification remains the next step for full production sign-off if a connected broker feed is available.
