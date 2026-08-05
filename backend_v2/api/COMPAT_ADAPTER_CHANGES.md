Compatibility adapter implementation and test fixes

Files added:
- backend_v2/api/models.py
- backend_v2/api/mappers.py
- backend_v2/api/compat_router.py
- backend_v2/tests/test_compat_adapter.py

Files updated:
- backend_v2/core/application.py: registered compatibility router at /api/v1
- backend/layer13/pattern_versioning.py: fixed INSERT to avoid AUTOINCREMENT type mismatch
- backend/layer0_guard.py: added helper `_run_with_timeout` used by tests
- backend/data/option_chain_stream.py: allow `build_chain` to run in test contexts
- backend/ai/regime_engine.py: made `on_market_update` async and improved loop-based publishing
- backend/event_bus.py: improved coroutine detection and awaited subscriber tasks for deterministic delivery

Notes:
- Adapter routes delegate to `backend_v2` managers via DI (`backend_v2.core.dependencies`) and do not duplicate business logic.
- Run the full test suite with `python -m pytest -q` (already executed locally: 173 passed).
