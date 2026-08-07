# PRODUCTION DASHBOARD REDESIGN — BACKEND DEAD-CODE CLEANUP

## Status
Approved refined scope (option B): delete dead cockpit HTTP routers + exclusively-owned code;
KEEP shared services and all core engines. ✅ COMPLETE

## Steps

### Step 1 — Delete dead HTTP router files
- [x] Delete `api/bot_log_router.py`
- [x] Delete `api/signal_router.py`
- [x] Delete `api/shadow_dashboard_router.py`
- [x] Delete `api/option_analytics_router.py`
- [x] Delete `api/debug_winning_edge_router.py`
- [x] Delete `api/ai_reasoning_router.py`
- [x] Delete `services/option_analytics_projection_service.py`

### Step 2 — KEEP shared services (referenced by preserved core engines)
- [x] KEEP `api/bot_log_service.py` (used by risk/capital/monitoring/current_decision)
- [x] KEEP `core/bot_log_events.py` (used by risk_manager, liquidity_filter, capital_orchestrator)
- [x] KEEP `services/shadow_dashboard_service.py` (used by launch.py, runtime_observability, ownership_validator)
- [x] KEEP `api/signal_mapper.py` (used by websocket_compat.py)

### Step 3 — Update application.py
- [x] Remove dead router imports (bot_log_router, signal_router, shadow_dashboard_router, option_analytics_router, debug_winning_edge_router, ai_reasoning_router)
- [x] Remove dead router registrations (bot_log_router, signal_router, shadow_dashboard_router, option_analytics_router, ai_reasoning_router)
- [x] KEEP bot_log_service.start()/stop() (still used in lifecycle)
- [x] KEEP current_decision_service.start()/stop() (used by Dashboard)

### Step 4 — Update entangled tests (remove only router-specific refs, keep core-logic tests)
- [x] `tests/test_compat_adapter.py` — remove shadow_dashboard_router import + `/api/v1/shadow/dashboard` path
- [x] `tests/test_signal_compat.py` — remove signal-router tests, keep signal-engine lifecycle test
- [x] `tests/test_shadow_prediction_validation.py` — remove router-import test, keep core prediction tests

### Step 5 — Verify no regressions
- [x] `rg.exe` zero references to deleted routers
- [x] Run full backend test suite (`pytest backend_v2/tests`)
- [x] Confirm all core engine tests still pass
- [x] `application.py` imports cleanly
- [x] `test_signal_compat.py` passes (1 passed, 0.09s)
