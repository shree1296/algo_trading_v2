# Deleted Files Report — SAFE_TO_REMOVE Cleanup

> **Generated:** 2026-07-21  
> **Classification Source:** `backend_v2/debug_reports/dead_code_report.md`  
> **Policy:** Only files classified **SAFE_TO_REMOVE** (not referenced by production code, tools, or backend_v2) were deleted.  
> **Total files removed:** **93**  
> **Total files remaining in `backend/`:** **78** (NEEDS_MIGRATION + UNKNOWN + 2 restored)

---

## Deletion Progress

| Group | Category | Files Deleted | Status |
|---|---|---|---|
| 1 | AI Modules | 7 | ✅ Deleted |
| 2 | Analytics Modules | 14 | ✅ Deleted |
| 3 | API Route Modules | 21 | ✅ Deleted |
| 4 | Data Modules | 12 | ✅ Deleted |
| 5 | Learning Modules | 7 | ✅ Deleted |
| 6 | Market Modules | 1 (only `__init__.py`) | ⚠️ `holidays.py` & `session.py` restored (deps of `market_calendar.py`) |
| 7 | Strategy Modules | 5 | ✅ Deleted |
| 8 | Layer13 Pattern Modules | 6 | ✅ Deleted |
| 9 | Other Internal Modules | 8 | ✅ Deleted |
| 10 | Storage/Misc Internal | 12 | ✅ Deleted |
| **Total** | **10 groups** | **93** | **✅ Startup verified (103 routes)** |

---

## Complete File List (93 files deleted, 2 restored)

### Group 1: AI Modules (7)
```
backend/ai/adaptive_weight_engine.py
backend/ai/composite_engine.py
backend/ai/failure_library.py
backend/ai/improvement_engine.py
backend/ai/learning_engine.py
backend/ai/learning_engine_phase9.py
backend/ai/market_data_health.py
```

### Group 2: Analytics Modules (14)
```
backend/analytics/__init__.py
backend/analytics/backtest_utils.py
backend/analytics/base_scanner.py
backend/analytics/execution_analytics.py
backend/analytics/execution_optimizer.py
backend/analytics/execution_quality.py
backend/analytics/live_signal_logger.py
backend/analytics/live_signal_monitor.py
backend/analytics/logger.py
backend/analytics/market_state_store.py
backend/analytics/phase4_structure_gate.py
backend/analytics/signal_engine.py
backend/analytics/utils.py
backend/analytics/trade_journal.py
```

### Group 3: API Route Modules (21)
```
backend/api/__init__.py
backend/api/temp_test_routes.py
backend/api/routes/__init__.py
backend/api/routes/adaptive_ai.py
backend/api/routes/ai_routes.py
backend/api/routes/brain_engine.py
backend/api/routes/debug.py
backend/api/routes/debug_routes.py
backend/api/routes/execution_engine.py
backend/api/routes/execution_stream.py
backend/api/routes/instrument_service.py
backend/api/routes/main_distributed.py
backend/api/routes/market_routes.py
backend/api/routes/market_stream_service.py
backend/api/routes/oi_build_up_engine.py
backend/api/routes/option_chain_stream.py
backend/api/routes/pnl_tracker.py
backend/api/routes/position_manager.py
backend/api/routes/risk_gate.py
backend/api/routes/scanner_stream.py
backend/api/routes/stream_processor.py
```

### Group 4: Data Modules (12)
```
backend/data/__init__.py
backend/data/dashboard_service.py
backend/data/instrument_service.py
backend/data/market_bus.py
backend/data/market_data_gateway.py
backend/data/option_chain_service.py
backend/data/option_chain_stream.py
backend/data/option_chain_worker.py
backend/data/option_recorder.py
backend/data/scanner_orchestrator.py
backend/data/scanner_stream.py
backend/data/scanner_worker.py
```

### Group 5: Learning Modules (7)
```
backend/learning/learning_orchestrator.py
backend/learning/master_dataset_generator.py
backend/learning/outcome_tracker.py
backend/learning/performance_analytics.py
backend/learning/prediction_accuracy_engine.py
backend/learning/prediction_capture_engine.py
backend/learning/prediction_tracker.py
```

### Group 6: Market Modules (1 deleted, 2 restored)
Deleted:
```
backend/market/__init__.py
```
Restored (dependencies of `market_calendar.py` → `dashboard_router.py`):
```
backend/market/holidays.py
backend/market/session.py
```

### Group 7: Strategy Modules (5)
```
backend/strategy/__init__.py
backend/strategy/bracket_order_manager.py
backend/strategy/market_regimes.py
backend/strategy/option_chain_generator.py
backend/strategy/order_reconciler.py
```

### Group 8: Layer13 Pattern Modules (6)
```
backend/layer13/__init__.py
backend/layer13/pattern_aging.py
backend/layer13/pattern_confidence.py
backend/layer13/pattern_feed.py
backend/layer13/pattern_promoter.py
backend/layer13/pattern_publisher.py
```

### Group 9: Other Internal Modules (8)
```
backend/ai/FeatureEngine.py
backend/ai/prediction_db.py
backend/ai/regime_service.py
backend/analytics/probability_engine.py
backend/analytics/signal_engine_v7.py
backend/analytics/signal_lifecycle_manager.py
backend/analytics/signal_performance_tracker.py
backend/analytics/signal_quality_scorer.py
```

### Group 10: Storage/Misc Internal (12)
```
backend/storage/market_snapshot_service.py
backend/storage/meta_ai_engine.py
backend/storage/prediction_repository.py
backend/storage/database_monitor.py
backend/storage/verify_layer7_integrity.py
backend/broker/__init__.py
backend/broker/verify_regime_outputs.py
backend/core/prediction_store.py
backend/analytics/signal_store.py
backend/analytics/max_pain_tracker.py
backend/analytics/max_pain_monitor.py
backend/analytics/portfolio_engine.py
```

---

## Verification Results

### Startup
| Check | Result |
|---|---|
| `create_app()` — FastAPI app factory | ✅ 103 routes registered |
| `EventBus` initialization | ✅ EventBus loaded, subscribers cleared on shutdown |
| `Settings` resolution | ✅ `backend_v2.config` |
| `market_feed` import chain | ✅ Clean load |
| 23-layer bootstrap | ✅ All layers initialized successfully |

### Tests
| Metric | Value |
|---|---|
| Total tests | 303 |
| Passed | **251** ✅ |
| Failed | **52** (all pre-existing, unrelated to deletions) |
| Pre-existing failures | `RuntimeError: ExecutionEngine must be injected`, `SignalManager requires injected SignalEngine`, `No SIGNAL_GENERATED_EVENT captured`, `assert 404 == 200`, etc. |

### API Routes
| Route Group | Status |
|---|---|
| `/health` | ✅ Registered |
| `/api/v1/*` (compat, broker, monitoring, option_chain, scanner, shadow_dashboard, signal, dashboard) | ✅ Registered |
| `/api/v2/portfolio` | ✅ Registered |
| `/debug/*` | ✅ Registered |
| WebSocket routes | ✅ Registered |

### Dashboard
| Endpoint | Status |
|---|---|
| Dashboard routers | ✅ Included in app |
| Portfolio router | ✅ Included |
| Current decision router | ✅ Included |
| Bot log router | ✅ Included |

---

## Files Preserved (NEEDS_MIGRATION — not deleted)

These 18 files are still referenced by `backend_v2` and must be replaced before removal:

| # | File | Referenced By |
|---|---|---|
| 1 | `backend/core/application_lifecycle.py` | 5 backend_v2 files |
| 2 | `backend/broker/zerodha/kite_client.py` | 3 backend_v2 files |
| 3 | `backend/broker/zerodha/session_manager.py` | `market_feed.py` |
| 4 | `backend/broker/zerodha/auth.py` | `dependencies.py` |
| 5 | `backend/broker/zerodha/__init__.py` | Package init for broker |
| 6 | `backend/config/settings.py` | (resolved — but kept for safety) |
| 7 | `backend/market/market_calendar.py` | `dashboard_router.py` |
| 8 | `backend/market/holidays.py` | `market_calendar.py` chain |
| 9 | `backend/market/session.py` | `market_calendar.py` chain |
| 10 | `backend/core/market_state.py` | `test_shutdown_lifecycle.py` |
| 11 | `backend/main.py` | `tools/debug_backend.py`, `tools/verify_backend.py`, `tests/test_swagger_docs.py` |
| 12 | `backend/storage/prediction_db.py` | `tools/db_inspect.py` |
| 13 | `backend/layer0_guard.py` | `tools/debug_backend.py`, `tests/test_layer0_guard.py` |
| 14 | `backend/risk/execution_engine.py` | `execution_engine.py` (root) |
| 15 | `backend/risk/live_event_loop.py` | `live_event_loop.py` (root) |
| 16 | `backend/api/routes/scanner_control.py` | `scanner_state.py` (root) |
| 17 | `backend/event_bus.py` | Legacy internal chain |
| 18 | `backend/__init__.py` | Package init |

---

## Recovery Instructions

If any failure is traced to these deletions, restore individual files:

```powershell
# Restore a single file from git
git checkout backend/ai/adaptive_weight_engine.py

# Restore all files in a group
git checkout -- backend/analytics/
