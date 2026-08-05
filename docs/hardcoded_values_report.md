# Hardcoded Values Report

> Generated using `ripgrep` across the Algo Trading V2 codebase.
> Searched file types: `.py`, `.ts`, `.tsx` (excluding `venv/`, `node_modules/`, `__pycache__/`)

---

## 1. Hardcoded URLs / Endpoints

### 1.1 Backend URLs (http://127.0.0.1:8000)

| File | Line | Value |
|------|------|-------|
| `frontend/src/config/api.ts` | 3 | `"http://127.0.0.1:8000"` |
| `frontend/src/services/api.ts` | 4 | `baseURL: "http://127.0.0.1:8000"` |
| `frontend/src/hooks/useIndexStream.ts` | 63 | `'ws://127.0.0.1:8000/api/v1/ws/index-stream'` |
| `tools/verify_backend.py` | 55 | `"http://127.0.0.1:8000/health"` |
| `tools/runtime_backend_diagnostic.py` | 48 | `BACKEND_URL = "http://127.0.0.1:8000"` |
| `tools/runtime_backend_diagnostic.py` | 679 | `ws_url = f"ws://127.0.0.1:8000{self.endpoint}"` |
| `tools/debug_backend.py` | 58 | `s.connect(("127.0.0.1", 8000))` |
| `tools/raw.py` | 4 | `"http://127.0.0.1:8000/debug/livequotes/raw"` |
| `tools/kpis_debug.py` | 22 | `"backend_url": "http://127.0.0.1:8000"` |
| `tools/kpis_debug.py` | 334 | `ws_url = f"ws://127.0.0.1:8000/market-stream"` |
| `tools/kpis_debug.py` | 394 | `ws_url = f"ws://127.0.0.1:8000/market-stream"` |
| `tools/kpis_debug.py` | 462 | `WEBSOCKET_URL: 'ws://127.0.0.1:8000/market-stream'` |
| `tools/probe_api.py` | 4-8 | Multiple urls: `/health`, `/system/health`, `/feed-health`, etc. |
| `tools/test_debug_scanner_sse.py` | 4 | `"http://127.0.0.1:8000/debug/scanner/stream"` |
| `tools/debug_option_chain_data.py` | 189 | `"http://localhost:8000/api/v1/market/nifty-option-chain"` |
| `_debug_snapshots.py` | 77 | `'http://127.0.0.1:8000/api/v1/market/nifty-option-chain'` |
| `test_index_stream.py` | 33 | `WS_URL = "ws://127.0.0.1:8000/api/v1/ws/index-stream"` |
| `test_index_stream.py` | 34 | `OC_URL = "ws://127.0.0.1:8000/api/v1/ws/option-chain"` |
| `test_index_stream.py` | 35 | `DASHBOARD_URL = "http://127.0.0.1:8000/api/v1/market/dashboard"` |
| `test_live_stream_verification.py` | 28 | `WS_URL = "ws://127.0.0.1:8000/api/v2/ws/bot-log"` |
| `test_phase2_current_decision.py` | 18 | `BASE_URL = "http://127.0.0.1:8000"` |
| `tests/test_phase3_winning_edge.py` | 43 | `BASE_URL = "http://127.0.0.1:8000"` |
| `test_option_chain_live.py` | 42-43 | Multiple endpoints with hardcoded `127.0.0.1:8000` |
| `test_nifty_vs_banknifty.py` | 11 | `url = f"http://127.0.0.1:8000/api/v1/market/{api_endpoint}"` |
| `backend_v2/tests/debug_phase3_pipeline.py` | 39, 214 | `"http://127.0.0.1:8000/api/v1/dashboard/analytics"` |
| `backend_v2/scripts/diagnostic_pipeline.py` | 62, 440 | `DEFAULT_BASE_URL = "http://127.0.0.1:8000"` |
| `backend_v2/tools/live_engine_verification.py` | 24 | `DEFAULT_BASE_URL = "http://127.0.0.1:8000"` |

### 1.2 Frontend URLs (http://localhost:5173 / 127.0.0.1:5173)

| File | Line | Value |
|------|------|-------|
| `backend/main.py` | 181-184 | CORS origins: `"http://localhost:5173"`, `"http://127.0.0.1:5173"`, `"http://localhost"`, `"http://127.0.0.1"` |
| `backend_v2/core/application.py` | 207-210 | CORS origins: `"http://localhost:5173"`, `"http://127.0.0.1:5173"`, `"http://localhost"`, `"http://127.0.0.1"` |

### 1.3 Broker / API URLs

| File | Line | Value |
|------|------|-------|
| `backend_v2/core/dependencies.py` | 41 | `f"https://kite.zerodha.com/connect/login?api_key=..."` |
| `backend_v2/broker/zerodha/auth.py` | 58 | `f"https://kite.zerodha.com/connect/login"` |

---

## 2. Hardcoded Token / Symbol Mappings

| File | Line | Value |
|------|------|-------|
| `backend_v2/layer1_market/market_state.py` | 80-81 | `256265: "NIFTY"`, `260105: "BANKNIFTY"` |
| `backend_v2/layer1_market/market_snapshot_service.py` | 31-32 | `_INDEX_TOKENS = {256265: "NIFTY", 260105: "BANKNIFTY", 264969: "INDIA_VIX"}` |
| `backend_v2/layer1_market/sub_clean.py` | 36-37 | `"NIFTY": 256265`, `"BANKNIFTY": 260105` |
| `backend_v2/layer1_market/subscription_manager.py` | 61-64 | Symbol name mappings |
| `backend_v2/debug_market_pipeline.py` | 387, 522, 1018 | `index_tokens = {256265: "NIFTY", 260105: "BANKNIFTY", 264969: "INDIA VIX"}` |
| `backend_v2/api/websocket_compat.py` | 24-29, 46-49, 323-326 | Symbol normalization maps |
| `backend_v2/api/option_chain_router.py` | 150-153 | `lookup_keys` for NIFTY/BANKNIFTY |
| `backend_v2/layer3_optionchain/analytics_service.py` | 28-31 | `"NIFTY 50": "NIFTY"`, `"NIFTY BANK": "BANKNIFTY"` |
| `backend_v2/layer3_optionchain/analytics_service.py` | 178 | `live_keys` lookup |
| `backend/ai/outcome_evaluator.py` | 24-25 | `"NIFTY": 256265`, `"BANKNIFTY": 260105` |
| `backend/data/subscription_manager.py` | 18-19 | `"NIFTY": 256265`, `"BANKNIFTY": 260105` |
| `backend/data/option_chain_stream.py` | 26-27 | `"NIFTY": 50`, `"BANKNIFTY": 100` (strike intervals) |
| `test_zerodha_live_stream.py` | 18-19 | `256265: "NIFTY"`, `260105: "BANKNIFTY"` |

---

## 3. Hardcoded Ports

| File | Line | Value |
|------|------|-------|
| `backend/main.py` | 313 | `port=8000` |
| `frontend/vite.config.ts` | 9 | `port: 5173` |
| `tools/verify_backend.py` | 80 | `"--port", "8000"` |
| `tools/kpis_debug.py` | 453 | `API_BASE_URL: 'http://127.0.0.1:8000'` |

---

## 4. Hardcoded Timeout Values

### 4.1 Timeouts (seconds)

| File | Line | Value |
|------|------|-------|
| `backend_v2/broker/zerodha/retry_policy.py` | 13 | `timeout=10.0` |
| `backend_v2/broker/zerodha/kite_client.py` | 74 | `timeout=30.0` |
| `backend_v2/core/current_decision_service.py` | 46 | `SIGNAL_TIMEOUT_SECONDS = 300` |
| `backend_v2/api/websocket_compat.py` | 244, 558, 704 | `timeout=1.0` |
| `backend_v2/api/bot_log_service.py` | 242 | `timeout=30.0` |
| `backend_v2/layer1_market/market_feed.py` | 54 | `_CONNECT_TIMEOUT_SECONDS = 30.0` |
| `backend_v2/layer1_market/sub_clean.py` | 110 | `timeout=30` |
| `backend_v2/layer1_market/subscription_manager.py` | 127 | `timeout=30` |
| `backend_v2/layer9_execution/order_status_poller.py` | 36 | `ORDER_TIMEOUT_SECONDS = 300` |
| `backend_v2/layer2_runtime/heartbeat.py` | 86 | `timeout=2` |
| `backend_v2/launch.py` | 50 | `"180"` (startup timeout default) |
| `backend_v2/launch.py` | 187, 467 | `timeout=5` (process wait) |
| `backend_v2/launch.py` | 502 | `timeout=2` |
| `backend/layer0_guard.py` | 58 | `timeout=10` |
| `backend_v2/layer0_system/storage_lifecycle_manager.py` | 243 | `timeout=0.5` |
| `tools/runtime_backend_diagnostic.py` | 49-54 | `TIMEOUT=5`, `DEFAULT=10`, `FAST=3`, `NORMAL=10`, `MARKET=30`, `DOWNLOAD=60` |
| `tools/kpis_debug.py` | 77 | `timeout=5` |
| `tools/kpis_debug.py` | 117 | `timeout=2` |
| `tools/kpis_debug.py` | 154, 337, 374, 395 | `timeout=5` |
| `tools/debug_option_chain_data.py` | 189 | `timeout=10` |
| `tools/probe_api.py` | 13 | `timeout=10` |
| `tools/verify_backend.py` | 55 | `timeout=5` |
| `frontend/src/dashboard_v2/Services/dashboardApi.ts` | 25 | `timeout: 10000` (ms) |
| `frontend/src/dashboard_v2/Hooks/useOptionChain.ts` | 59 | `timeout: 8000` (ms) |

### 4.2 Poll Intervals

| File | Line | Value |
|------|------|-------|
| `backend_v2/layer9_execution/order_monitor.py` | 52 | `POLL_INTERVAL = 2.0` |
| `backend_v2/layer9_execution/order_status_poller.py` | 33 | `POLL_INTERVAL = 1.0` |
| `backend_v2/layer9_execution/position_synchronizer.py` | 45 | `POLL_INTERVAL = 5.0` |
| `backend_v2/api/bot_log_service.py` | 40 | `HEARTBEAT_INTERVAL = 5.0` |

### 4.3 Sleep / Delays

| File | Line | Value |
|------|------|-------|
| `backend/main.py` | 37 | `asyncio.sleep(30)` |
| `backend/main.py` | 46 | `asyncio.sleep(60)` |
| `backend/main.py` | 63 | `asyncio.sleep(120)` |
| `backend/strategy/simulator_stream.py` | 61 | `asyncio.sleep(1)` |
| `backend/risk/live_event_loop.py` | 27, 87 | `asyncio.sleep(1)`, `asyncio.sleep(2)` |
| `backend/data/subscription_manager.py` | 25, 34 | `asyncio.sleep(5)`, `asyncio.sleep(30)` |
| `backend/api/routes/websocket_routes.py` | 30, 53 | `asyncio.sleep(10)`, `asyncio.sleep(1)` |
| `backend/ai/outcome_evaluator.py` | 39 | `asyncio.sleep(5)` |
| `backend_v2/core/current_decision_service.py` | 383 | `asyncio.sleep(30)` |
| `backend_v2/layer1_market/sub_clean.py` | 100 | `asyncio.sleep(5)` |
| `backend_v2/layer1_market/subscription_manager.py` | 117 | `asyncio.sleep(5)` |
| `backend_v2/layer2_runtime/scheduler.py` | 70 | `asyncio.sleep(1)` |

---

## 5. Hardcoded Configuration / Settings & Defaults

### 5.1 Risk Limits

| File | Line | Value |
|------|------|-------|
| `backend/risk/risk_engine.py` | 7-9 | `MAX_OPEN_TRADES = 5`, `MAX_CAPITAL_USAGE = 0.30`, `MAX_RISK_PER_TRADE = 0.01` |
| `backend/risk/execution_engine.py` | 23-26 | `MAX_ALLOWED_SPREAD = 1.5`, `MAX_POSITION_SIZE = 50000.0`, `MAX_DAILY_LOSS = 10000.0`, `MAX_OPEN_TRADES = 5` |
| `backend_v2/layer9_execution/order_status_poller.py` | 35 | `MAX_LIVE_FAILURES = 5` |
| `backend_v2/layer9_execution/broker_router.py` | 149 | `MAX_RETRIES = 1` |
| `backend_v2/layer1_market/market_feed.py` | 51 | `_DEFAULT_MAX_RETRIES = 3` |
| `backend_v2/broker/zerodha/retry_policy.py` | 13 | `max_retries=3, base_delay=0.5` |
| `backend_v2/broker/zerodha/kite_client.py` | 74 | `max_retries=3, base_delay=0.5` |
| `backend/analytics/signal_engine.py` | 18 | `MAX_SPREAD = 2.0` |
| `backend/analytics/phase4_structure_gate.py` | 11 | `MAX_PAIN_JUMP_THRESHOLD = 3.0` |
| `backend/api/routes/risk_gate.py` | 6 | `MAX_TRADES = 3` |

### 5.2 Buffer / History Limits

| File | Line | Value |
|------|------|-------|
| `backend_v2/api/bot_log_service.py` | 37 | `MAX_RING_BUFFER_SIZE = 500` |
| `backend_v2/core/engine_trace.py` | 22-23 | `MAX_TRACES = 500`, `MAX_EVENTS = 5000` |
| `backend/analytics/option_chain_analytics.py` | 37 | `_MAX_CHAIN_HISTORY_ROWS = 5000` |
| `backend/data/option_recorder.py` | 17 | `CAPTURE_INTERVAL = 5` |
| `backend/data/option_chain_stream.py` | 253 | `_HISTORY_PERSIST_INTERVAL = 5.0` |
| `frontend/src/dashboard_v2/Hooks/useTradingCockpitStream.ts` | 94 | `MAX_EVENTS = 500` |
| `backend_v2/layer0_system/storage_lifecycle_manager.py` | 38-44 | `predictions_days=30`, `scanner_days=7`, `event_days=14`, `feature_days=3`, `archive_years=2`, `compress_after_days=30`, `vacuum_after_cleanup=True` |

### 5.3 DB / Testing Defaults

| File | Line | Value |
|------|------|-------|
| `backend_v2/layer9_execution/order_manager.py` | 159, 193 | `market_mode = ... else "MOCK"` |
| `backend_v2/layer9_execution/position_synchronizer.py` | 216, 233 | `"tradingsymbol": "NIFTY"` / `"BANKNIFTY"` (mock data) |
| `backend_v2/layer9_execution/order_monitor.py` | 210, 226, 242 | `"tradingsymbol": "NIFTY"` / `"BANKNIFTY"` / `"FINNIFTY"` (mock data) |
| `backend/strategy/market_simulator.py` | 76, 81, 143, 148 | Hardcoded `"NIFTY"`, `"BANKNIFTY"` (trading symbols) |

---

## 6. Hardcoded API Endpoints (in tests / tools)

| File | Line | Endpoint |
|------|------|----------|
| `tools/probe_api.py` | 4-8 | `/health`, `/api/v1/system/health`, `/api/v1/market/feed-health`, `/api/v1/websocket/health`, `/api/v1/market/regime` |
| `backend_v2/tests/debug_phase3_pipeline.py` | 214 | `"http://127.0.0.1:8000/openapi.json"` |
| `backend_v2/tools/live_engine_verification.py` | 306 | `"/api/v2/ws/bot-log"` |
| `backend_v2/tools/engine_trace_report.py` | 121 | `"/api/v2/ws/bot-log"` |
| `backend_v2/debug_market_pipeline.py` | 850-917 | `/api/v1/dashboard/header`, `/api/v1/dashboard/analytics`, `/api/v1/option-chain/analytics`, `/api/v1/broker/connection-status`, `/health` |
| `backend_v2/scripts/diagnostic_pipeline.py` | 72-357 | `/debug/websocket-status`, `/debug/live-quotes`, `/debug/subscriptions`, `/api/v1/market/dashboard`, `/debug/pipeline` |

---

## 7. Environment Variable Dependent Defaults

| Variable | Default | Used In |
|----------|---------|---------|
| `LOG_LEVEL` | `"INFO"` | `backend_v2/core/application.py:40` |
| `BACKEND_V2_HOST` | `"127.0.0.1"` | `backend_v2/launch.py:48` |
| `BACKEND_V2_PORT` | `os.getenv("PORT", "8000")` | `backend_v2/launch.py:49` |
| `BACKEND_V2_STARTUP_TIMEOUT` | `"180"` | `backend_v2/launch.py:50` |
| `FRONTEND_HOST` | `host` (from BACKEND_V2_HOST) | `backend_v2/launch.py:442` |
| `FRONTEND_PORT` | `"5173"` | `backend_v2/launch.py:443` |
| `MARKET_MODE` | `"LIVE"` | `backend_v2/config.py:52` |
| `DEBUG_EVENT_BUS` | `"0"` | `backend_v2/core/event_bus.py:10` |
| `ENVIRONMENT` | - (None check) | `backend_v2/api/routes/debug_inject.py:70` |
| `ENABLE_DEBUG_ENDPOINTS` | `"false"` | `backend_v2/api/routes/debug_inject.py:71` |
| `INIT_TOKEN_MAP_ON_IMPORT` | `"1"` | `backend_v2/layer1_market/market_state.py:532`, `scripts/fix_market_state_v2.py:366` |

---

## 8. Summary Statistics

| Category | Count |
|----------|-------|
| Hardcoded URLs (127.0.0.1:8000) | ~60+ occurrences across 25+ files |
| Hardcoded Ports (8000, 5173) | 10+ occurrences |
| Token/Symbol Mappings (256265, 260105) | ~30+ occurrences across 15+ files |
| Timeout Values | ~50+ occurrences across 25+ files |
| Hardcoded Risk/Config Limits | ~15+ occurrences |
| Sleep/Delay Values | ~20+ occurrences |
| Env Var Defaults | ~12 unique variables |

---

## Recommendations

1. **Centralize backend URL** into a single config/environment variable instead of hardcoding `127.0.0.1:8000` in 25+ files.
2. **Centralize token maps** (256265 → NIFTY, 260105 → BANKNIFTY) – these appear in 15+ files.
3. **Move timeout defaults** to a shared config module (e.g., `backend_v2/config/defaults.py`).
4. **Replace `time.sleep()` / `asyncio.sleep()`** with configurable poll intervals.
5. **Move risk parameters** (`MAX_OPEN_TRADES`, `MAX_CAPITAL_USAGE`, etc.) to configuration files.

