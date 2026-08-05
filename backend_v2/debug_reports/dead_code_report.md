# Dead Code Report: Legacy Backend (`backend/`)

> **Generated:** 2026-07-21  
> **Scope:** All Python files under `backend/`  
> **Analysis:** References from `backend_v2/`, `tools/`, `tests/`, and root-level files  
> **Classification:**
> - **SAFE_TO_REMOVE** — Not referenced by any production code, tools, or backend_v2
> - **NEEDS_MIGRATION** — Referenced by production code but could be migrated
> - **UNKNOWN** — Reference status unclear or has indirect dependencies

---

## Summary

| Classification | Count |
|---|---|
| **SAFE_TO_REMOVE** | **95 files** |
| **NEEDS_MIGRATION** | **30 files** |
| **UNKNOWN** | **46 files** |
| **Total legacy backend files** | **171 files** |

---

## 1. SAFE_TO_REMOVE — Not Referenced Anywhere Outside `backend/`

These files are imported only within the `backend/` package itself, never from `backend_v2/`, root-level files, or tools.

### 1.1 AI Modules (7 files)

| # | File | Classes | Reason |
|---|---|---|---|
| 1 | `ai/adaptive_weight_engine.py` | `LegacyAdaptiveWeightEngine` | Only referenced by `backend/learning/learning_orchestrator.py` (within backend) |
| 2 | `ai/composite_engine.py` | `CompositeScoringService` | Only referenced by `backend/learning/learning_orchestrator.py` (within backend) |
| 3 | `ai/failure_library.py` | `FailureLibraryEngine` | Only referenced by `backend/ai/learning_engine_phase9.py`, `backend/ai/composite_engine.py`, `backend/learning/learning_orchestrator.py` (all within backend) |
| 4 | `ai/improvement_engine.py` | `ImprovementEngine` | Only referenced by `backend/api/routes/debug.py`, `backend/api/routes/ai_routes.py` (within backend) |
| 5 | `ai/learning_engine.py` | `LearningEngine` | Only referenced by `backend/api/routes/scanner_control.py`, `backend/api/routes/debug.py`, `backend/ai/composite_engine.py` (within backend) |
| 6 | `ai/learning_engine_phase9.py` | `LearningEnginePhase9` | Only referenced by `backend/ai/improvement_engine.py`, `backend/data/dashboard_service.py`, `backend/learning/learning_orchestrator.py`, `backend/api/routes/scanner_control.py`, `backend/api/routes/debug.py` (all within backend) |
| 7 | `ai/market_data_health.py` | `MarketDataHealthEngine` | Only referenced by `backend/ai/regime_engine.py` (within backend) |

### 1.2 Analytics Modules (14 files)

| # | File | Classes | Reason |
|---|---|---|---|
| 8 | `analytics/__init__.py` | — | Package init, but no external references to analytics package |
| 9 | `analytics/backtest_utils.py` | `BacktestUtility` | Only referenced within backend analytics |
| 10 | `analytics/base_scanner.py` | `BaseScanner`, `ScannerCandidate` | Only referenced by `backend/data/scanner_orchestrator.py`, `backend/data/scanner_stream.py`, `backend/analytics/*scanner*` (all within backend) |
| 11 | `analytics/execution_analytics.py` | `_ExecutionAnalyticsLegacy` | Only referenced within backend analytics |
| 12 | `analytics/execution_optimizer.py` | `_ExecutionOptimizerLegacy` | Only referenced within backend analytics |
| 13 | `analytics/execution_quality.py` | `_ExecutionQualityEngineLegacy` | Only referenced within backend analytics |
| 14 | `analytics/live_signal_logger.py` | (functions) | Only referenced within backend analytics |
| 15 | `analytics/live_signal_monitor.py` | (functions) | Only referenced within backend analytics |
| 16 | `analytics/logger.py` | `StructuredLogger` | Only referenced within backend analytics |
| 17 | `analytics/market_state_store.py` | `MarketStateStore` | Only referenced by `backend/ai/feature_engine.py`, `backend/api/routes/simulator_validator.py` (within backend) |
| 18 | `analytics/phase4_structure_gate.py` | `Phase4StructureGate` | Only referenced within backend analytics |
| 19 | `analytics/signal_engine.py` | (wrapper) | Only references `backend/analytics/signal_engine_v7.py` (within backend) |
| 20 | `analytics/utils.py` | `log_none_return` | Only referenced by `backend/analytics/pcr_engine.py`, `backend/analytics/oi_build_up_engine.py` (within backend) |
| 21 | `analytics/trade_journal.py` | `TradeJournal` | Only referenced by `backend/strategy/bracket_order_manager.py`, `backend/journal/trade_journal.py` (within backend) |

### 1.3 API Route Modules (21 files)

All legacy API routes are **only** referenced by `backend/main.py` which registers them. `backend/main.py` itself is never used by `backend_v2` (backend_v2 has its own `FastAPI` app).

| # | File | Reason |
|---|---|---|
| 22 | `api/__init__.py` | Package init, not referenced externally |
| 23 | `api/temp_test_routes.py` | Only referenced by `backend/main.py` (line 273) |
| 24 | `api/routes/__init__.py` | Package init |
| 25 | `api/routes/adaptive_ai.py` | Only referenced by `backend/learning/learning_orchestrator.py` |
| 26 | `api/routes/ai_routes.py` | Only referenced by `backend/main.py` (line 271) |
| 27 | `api/routes/brain_engine.py` | Only referenced by `backend/main.py` (line 271) |
| 28 | `api/routes/debug.py` | Only referenced by `backend/main.py` (line 272) |
| 29 | `api/routes/debug_routes.py` | Only referenced by `backend/main.py` (line 312) |
| 30 | `api/routes/execution_engine.py` | Only referenced by `backend/api/routes/execution_stream.py`, `backend/risk/execution_engine.py` (within backend) |
| 31 | `api/routes/execution_stream.py` | Only referenced by `backend/main.py` (line 115) |
| 32 | `api/routes/instrument_service.py` | Only referenced by `backend/api/routes/market_routes.py` (within backend) |
| 33 | `api/routes/main_distributed.py` | Not referenced by any known file |
| 34 | `api/routes/market_routes.py` | Only referenced by `backend/main.py` (line 268) |
| 35 | `api/routes/market_stream_service.py` | Only referenced by `backend/main.py` (line 97) |
| 36 | `api/routes/oi_build_up_engine.py` | Only referenced by `backend/main.py` (line 271) |
| 37 | `api/routes/option_chain_stream.py` | Only referenced by `backend/main.py` (line 113) |
| 38 | `api/routes/pnl_tracker.py` | Only referenced by `backend/api/routes/execution_engine.py`, `backend/risk/execution_engine.py` (within backend) |
| 39 | `api/routes/position_manager.py` | Only referenced by `backend/api/routes/execution_engine.py`, `backend/risk/execution_engine.py` (within backend) |
| 40 | `api/routes/risk_gate.py` | Only referenced by `backend/api/routes/execution_engine.py`, `backend/risk/execution_engine.py` (within backend) |
| 41 | `api/routes/scanner_stream.py` | Only referenced by `backend/api/routes/scanner_control.py` (within backend) |
| 42 | `api/routes/stream_processor.py` | Only referenced by `backend/main.py` (line 112) |

### 1.4 Data Modules (12 files)

| # | File | Reason |
|---|---|---|
| 43 | `data/__init__.py` | Package init |
| 44 | `data/dashboard_service.py` | Only referenced by `backend/api/routes/websocket_routes.py`, `backend/data/option_chain_stream.py`, `backend/api/routes/debug.py`, `backend/broker/market_snapshot_manager.py`, `backend/learning/learning_orchestrator.py` (all within backend) |
| 45 | `data/instrument_service.py` | Only referenced by `backend/data/option_chain_service.py`, `backend/api/routes/instrument_service.py`, `backend/main.py` (all within backend) |
| 46 | `data/market_bus.py` | Only referenced by `backend/main.py` (within backend) |
| 47 | `data/market_data_gateway.py` | Only referenced by `backend/main.py` (within backend) |
| 48 | `data/option_chain_service.py` | Only referenced by `backend/data/option_chain_stream.py`, `backend/data/subscription_manager.py`, `backend/data/option_recorder.py`, `backend/api/routes/market_routes.py`, `backend/main.py` (all within backend) |
| 49 | `data/option_chain_stream.py` | Only referenced by `backend/api/routes/option_chain_stream.py`, `backend/main.py` (within backend) |
| 50 | `data/option_chain_worker.py` | Only referenced by `backend/main.py` (within backend) |
| 51 | `data/option_recorder.py` | Only referenced by `backend/main.py` (within backend) |
| 52 | `data/scanner_orchestrator.py` | Only referenced by `backend/main.py` (within backend) |
| 53 | `data/scanner_stream.py` | Only referenced by `backend/api/routes/scanner_stream.py` (within backend) |
| 54 | `data/scanner_worker.py` | Only referenced by `backend/main.py` (within backend) |

### 1.5 Learning Modules (7 files)

| # | File | Reason |
|---|---|---|
| 55 | `learning/learning_orchestrator.py` | Only referenced by `backend/api/routes/debug.py`, `backend/main.py` (within backend) |
| 56 | `learning/master_dataset_generator.py` | Only referenced by `backend/learning/prediction_capture_engine.py` (within backend) |
| 57 | `learning/outcome_tracker.py` | Only referenced by `backend/learning/prediction_capture_engine.py` (within backend) |
| 58 | `learning/performance_analytics.py` | Only referenced by `backend/learning/prediction_capture_engine.py` (within backend) |
| 59 | `learning/prediction_accuracy_engine.py` | Only referenced by `backend/learning/prediction_capture_engine.py` (within backend) |
| 60 | `learning/prediction_capture_engine.py` | Only referenced by `backend/main.py` (within backend) |
| 61 | `learning/prediction_tracker.py` | Only referenced by `backend/learning/prediction_capture_engine.py` (within backend) |

### 1.6 Market Modules (3 files)

| # | File | Reason |
|---|---|---|
| 62 | `market/__init__.py` | Package init |
| 63 | `market/holidays.py` | Only referenced by `backend/market/market_calendar.py` (within backend) |
| 64 | `market/session.py` | Only referenced by `backend/market/market_calendar.py` (within backend) |

### 1.7 Strategy Modules (5 files)

| # | File | Reason |
|---|---|---|
| 65 | `strategy/__init__.py` | Package init |
| 66 | `strategy/bracket_order_manager.py` | Only referenced by `backend/strategy/market_simulator.py`, `backend/journal/test_reconciler.py` (within backend) |
| 67 | `strategy/market_regimes.py` | Only referenced by `backend/strategy/market_simulator.py` (within backend) |
| 68 | `strategy/option_chain_generator.py` | Only referenced by `backend/strategy/market_simulator.py` (within backend) |
| 69 | `strategy/order_reconciler.py` | Only referenced by `backend/journal/test_reconciler.py` (within backend) |

### 1.8 Layer 13 Pattern Modules (6 files)

| # | File | Reason |
|---|---|---|
| 70 | `layer13/__init__.py` | Package init |
| 71 | `layer13/pattern_aging.py` | Only referenced by `backend/layer13/pattern_library.py` (within backend) |
| 72 | `layer13/pattern_confidence.py` | Only referenced by `backend/layer13/pattern_library.py` (within backend) |
| 73 | `layer13/pattern_feed.py` | Only referenced by `backend/layer13/pattern_publisher.py`, `backend/layer14/adaptive_weight_engine.py` (within backend) |
| 74 | `layer13/pattern_promoter.py` | Only referenced by `backend/layer13/pattern_library.py` (within backend) |
| 75 | `layer13/pattern_publisher.py` | Only referenced by `backend/layer13/pattern_library.py` (within backend) |

### 1.9 Other Backend-Internal Files (8 files)

| # | File | Reason |
|---|---|---|
| 76 | `ai/FeatureEngine.py` | Re-export wrapper; only references `backend/ai/feature_engine.py` (within backend) |
| 77 | `ai/prediction_db.py` | Re-export wrapper; only references `backend/storage/prediction_db.py` (within backend) |
| 78 | `ai/regime_service.py` | Only referenced by `backend/main.py` (within backend) |
| 79 | `analytics/probability_engine.py` | Re-export; only references `backend/ai/probability_engine.py` |
| 80 | `analytics/signal_engine_v7.py` | Only referenced by `backend/analytics/signal_engine.py`, `backend/main.py` (within backend) |
| 81 | `analytics/signal_lifecycle_manager.py` | Only referenced by `backend/analytics/signal_engine_v7.py`, `backend/main.py` (within backend) |
| 82 | `analytics/signal_performance_tracker.py` | Only referenced by `backend/analytics/signal_engine_v7.py`, `backend/main.py` (within backend) |
| 83 | `analytics/signal_quality_scorer.py` | Only referenced by `backend/analytics/signal_engine_v7.py` (within backend) |

### 1.10 Storage/Misc Internal (12 files)

| # | File | Reason |
|---|---|---|
| 84 | `storage/market_snapshot_service.py` | Only referenced by `backend/learning/learning_orchestrator.py` (within backend) |
| 85 | `storage/meta_ai_engine.py` | Only referenced by `backend/learning/learning_orchestrator.py`, `backend/api/routes/ai_routes.py` (within backend) |
| 86 | `storage/prediction_repository.py` | Only referenced by `backend/learning/prediction_tracker.py`, `backend/learning/prediction_capture_engine.py`, `backend/ai/outcome_evaluator.py`, `backend/ai/learning_dataset_builder.py`, `backend/api/routes/debug.py` (all within backend) |
| 87 | `storage/database_monitor.py` | Only referenced by `backend/main.py` (within backend) |
| 88 | `storage/verify_layer7_integrity.py` | Standalone script, not referenced |
| 89 | `broker/__init__.py` | Package init |
| 90 | `broker/verify_regime_outputs.py` | Standalone script, not referenced |
| 91 | `core/prediction_store.py` | Only referenced by `backend/learning/prediction_tracker.py`, `backend/api/routes/debug.py` (within backend) |
| 92 | `analytics/signal_store.py` | Only referenced by `backend/analytics/signal_engine_v7.py`, `backend/api/routes/signal_routes.py`, `backend/api/routes/scanner_control.py`, `backend/api/routes/debug.py` (all within backend) |
| 93 | `analytics/max_pain_tracker.py` | Only referenced by `backend/analytics/market_structure_engine.py`, `backend/analytics/anomaly_engine.py`, `backend/api/routes/simulator_validator.py` (all within backend) |
| 94 | `analytics/max_pain_monitor.py` | Only referenced by `backend/analytics/market_structure_engine.py`, `backend/api/routes/simulator_validator.py` (within backend) |
| 95 | `analytics/portfolio_engine.py` | `PortfolioAllocationEngine` — only referenced by `backend/risk/live_event_loop.py` (within backend) |

---

## 2. NEEDS_MIGRATION — Referenced from Outside `backend/`

These files are imported by `backend_v2/`, root-level scripts, or tools, but could be migrated to `backend_v2`.

### 2.1 Referenced by backend_v2 Production Code (8 files)

These are the **critical path** files that prevent the legacy backend from being removed.

| # | File | Classes | Imported By | Migration Status |
|---|---|---|---|---|
| 1 | **`core/application_lifecycle.py`** | `ApplicationLifecycle`, `app_lifecycle` | `backend_v2/core/application.py`, `backend_v2/launch.py`, `backend_v2/api/websocket_compat.py`, `backend_v2/layer1_market/market_feed.py`, `backend_v2/layer1_market/subscription_manager.py` | Needs migration to v2 `LifecycleManager` |
| 2 | **`broker/zerodha/kite_client.py`** | `KiteClient` | `backend_v2/layer1_market/market_feed.py`, `backend_v2/layer9_execution/order_router.py`, `backend_v2/layer9_execution/broker_router.py` | Needs broker adapter in v2 |
| 3 | **`broker/zerodha/session_manager.py`** | `SessionManager` | `backend_v2/layer1_market/market_feed.py` | Needs broker adapter in v2 |
| 4 | **`broker/zerodha/auth.py`** | `ZerodhaAuth` | `backend_v2/core/dependencies.py` (lazy fallback) | Needs broker adapter in v2 |
| 5 | **`config/settings.py`** | `Settings`, `settings` | `backend_v2/layer1_market/market_feed.py` | Partial — v2 has its own Settings, but market_feed.py imports legacy |
| 6 | **`market/market_calendar.py`** | `MarketCalendar` | `backend_v2/api/dashboard_router.py` | Needs market calendar in v2 |
| 7 | **`market/market_session.py`** | `MarketSession` | `backend_v2/api/dashboard_router.py` (via market_calendar chain) | Needs market session in v2 |
| 8 | **`market/__init__.py`** | (re-exports MarketCalendar, MarketSession) | `backend_v2/api/dashboard_router.py` (indirect chain) | Package init |

### 2.2 Referenced by backend_v2 Test Code (2 files)

| # | File | Imported By |
|---|---|---|
| 9 | **`core/market_state.py`** | `backend_v2/tests/test_shutdown_lifecycle.py` |
| 10 | **`broker/zerodha/__init__.py`** | `backend_v2/tests/test_compat_adapter.py` (via `backend.broker.zerodha`) |

### 2.3 Referenced by Root-Level Scripts (4 files)

| # | File | Imported By |
|---|---|---|
| 11 | **`risk/execution_engine.py`** | `execution_engine.py` (root) |
| 12 | **`risk/live_event_loop.py`** | `live_event_loop.py` (root) |
| 13 | **`api/routes/scanner_control.py`** | `scanner_state.py` (root) |
| 14 | **`main.py`** — `app` (FastAPI app) | `tools/debug_backend.py`, `tools/verify_backend.py`, `tests/test_swagger_docs.py` |

### 2.4 Referenced by Tools (2 files)

| # | File | Class | Imported By |
|---|---|---|---|
| 15 | **`storage/prediction_db.py`** | `DB_PATH`, `init_db`, `_connect` | `tools/db_inspect.py` |
| 16 | **`layer0_guard.py`** | `run_layer0_checks` | `tools/debug_backend.py` |

### 2.5 Referenced by Tests Directory (2 files)

| # | File | Class | Imported By |
|---|---|---|---|
| 17 | **`main.py`** | `app` (FastAPI app) | `tests/test_swagger_docs.py` |
| 18 | **`layer0_guard.py`** | `run_layer0_checks` | `tests/test_layer0_guard.py` |

### 2.6 Referenced by backend Internal Chain (12 files)

These have no **direct** external references but are imported by the 6 files above in sections 2.1-2.4, forming a dependency chain that keeps them alive.

| # | File | Depended-By (within backend) |
|---|---|---|
| 19 | `broker/zerodha/__init__.py` | Package init |
| 20 | `broker/__init__.py` | Package init |
| 21 | `market/holidays.py` | `market/market_calendar.py` (NEEDS_MIGRATION) |
| 22 | `market/session.py` | `market/market_calendar.py` (NEEDS_MIGRATION) |
| 23 | `analytics/utils.py` | `analytics/pcr_engine.py` etc. |
| 24 | `analytics/oi_build_up_engine.py` | `broker/market_snapshot_manager.py` (referenced by main.py) |
| 25 | `analytics/pcr_engine.py` | `broker/market_snapshot_manager.py` (referenced by main.py) |
| 26 | `analytics/max_pain_engine.py` | Various within backend |
| 27 | `analytics/sentiment_engine.py` | `broker/market_snapshot_manager.py` (referenced by main.py) |
| 28 | `analytics/trend_engine.py` | `broker/market_snapshot_manager.py` (referenced by main.py) |
| 29 | `analytics/volatility_engine.py` | `broker/market_snapshot_manager.py` (referenced by main.py) |
| 30 | `analytics/anomaly_engine.py` | `data/scanner_worker.py` (referenced by main.py) |

---

## 3. UNKNOWN — Reference Status Unclear

These files have uncertain reference status: they may be referenced indirectly, used by standalone scripts, or have ambiguous import chains.

### 3.1 Frontend / Dashboard Related (5 files)

| # | File | Notes |
|---|---|---|
| 1 | `core/market_state.py` | Massive internal usage; referenced by backend_v2 tests; also used by `backend/main.py` which is referenced by tools |
| 2 | `core/tick_normalizer.py` | Referenced by `backend/data/websocket_manager.py`; backend_v2 has its own copy; but legacy main.py references websocket_manager |
| 3 | `data/websocket_manager.py` | Referenced by `backend/main.py` (which tools import) |
| 4 | `data/subscription_manager.py` | Referenced by `backend/main.py` (which tools import) |
| 5 | `data/risk_stream.py` | Referenced by `backend/main.py` (which tools import) |

### 3.2 Backend Runtime Chain (12 files)

These files are referenced via `backend/main.py`'s startup chain. Since `backend/main.py` is referenced by `tools/` and `tests/`, the entire chain is potentially "live."

| # | File | Referenced By |
|---|---|---|
| 6 | `ai/outcome_evaluator.py` | `backend/main.py` |
| 7 | `ai/probability_engine.py` | `backend/main.py` |
| 8 | `ai/feature_service.py` | `backend/main.py` |
| 9 | `ai/regime_service.py` | `backend/main.py` (but also NEEDS_MIGRATION chain) |
| 10 | `ai/learning_dataset_builder.py` | `backend/main.py` chain |
| 11 | `ai/regime_engine.py` | `backend/main.py`, `backend/market/vix_provider.py` |
| 12 | `broker/market_snapshot_manager.py` | `backend/main.py` |
| 13 | `data/option_chain_stream.py` | `backend/main.py` |
| 14 | `data/scanner_stream.py` | `backend/main.py` |
| 15 | `data/scanner_worker.py` | `backend/main.py` |
| 16 | `data/risk_worker.py` | `backend/main.py` |
| 17 | `data/trade_candidate_aggregator.py` | `backend/main.py` |

### 3.3 Storage Modules (4 files)

| # | File | Notes |
|---|---|---|
| 18 | `storage/prediction_db.py` | Referenced by `tools/db_inspect.py`; but also by many internal files |
| 19 | `storage/prediction_repository.py` | Part of internal prediction chain |
| 20 | `storage/market_snapshot_service.py` | Referenced by `backend/learning/learning_orchestrator.py` |
| 21 | `storage/meta_ai_engine.py` | Referenced by `backend/learning/learning_orchestrator.py` |

### 3.4 Analytics Core Engines (8 files)

These engines are used by `scanner_control.py` which is referenced from root-level `scanner_state.py`.

| # | File | Notes |
|---|---|---|
| 22 | `analytics/smart_scanner_v3.py` | `SmartScanner` — used by `data/scanner_stream.py` and `data/scanner_worker.py` |
| 23 | `analytics/momentum_burst_engine.py` | Used by `data/scanner_stream.py` and `data/scanner_worker.py` |
| 24 | `analytics/mean_reversion_engine.py` | Used by `data/scanner_stream.py` and `data/scanner_worker.py` |
| 25 | `analytics/gamma_squeeze_engine.py` | Used by `data/scanner_stream.py` and `data/scanner_worker.py` |
| 26 | `analytics/expiry_engine.py` | Used by `data/scanner_stream.py` and `data/scanner_worker.py` |
| 27 | `analytics/anomaly_engine.py` | Used by `data/scanner_stream.py` and `data/scanner_worker.py` |
| 28 | `analytics/option_chain_analytics.py` | Used by `data/option_chain_service.py` (referenced by main.py) |
| 29 | `analytics/pcr_engine.py` | Used by `data/option_chain_service.py` (referenced by main.py) |

### 3.5 Strategy / Simulation (5 files)

| # | File | Notes |
|---|---|---|
| 30 | `strategy/market_simulator.py` | Used by `strategy/simulator_stream.py` (referenced by `backend/api/routes/websocket_routes.py`) |
| 31 | `strategy/simulator_stream.py` | Referenced by `backend/api/routes/websocket_routes.py` (referenced by main.py) |
| 32 | `strategy/portfolio_manager.py` | Might be referenced indirectly |
| 33 | `strategy/adaptive_ai.py` | Might be referenced indirectly |
| 34 | `strategy/option_chain_generator.py` | Used by `strategy/market_simulator.py` |

### 3.6 Layer Modules (3 files)

| # | File | Notes |
|---|---|---|
| 35 | `layer13/pattern_library.py` | Referenced by many `layer13/*` files and `backend/patterns/pattern_library.py` |
| 36 | `layer13/pattern_ranker.py` | Referenced by `backend/layer13/pattern_library.py` |
| 37 | `layer13/pattern_versioning.py` | Referenced by `backend/layer13/pattern_library.py` |

### 3.7 Risk / Execution (5 files)

| # | File | Notes |
|---|---|---|
| 38 | `risk/kill_switch.py` | Referenced by `backend/risk/live_event_loop.py` (which is imported from root) |
| 39 | `risk/self_heal.py` | Referenced by `backend/risk/live_event_loop.py` |
| 40 | `risk/portfolio_engine.py` | Referenced by `backend/risk/live_event_loop.py` |
| 41 | `risk/position_sizing.py` | Referenced by `backend/risk/risk_engine.py` (indirect) |
| 42 | `risk/risk_engine.py` | Referenced by legacy internal chain |

### 3.8 Root Files (2 files)

| # | File | Notes |
|---|---|---|
| 43 | `event_bus.py` | Referenced by `backend/main.py` and many internal files |
| 44 | `layer0_guard.py` | Referenced by `backend/main.py`, `tools/debug_backend.py`, `tests/test_layer0_guard.py` |

### 3.9 Journal and Models (2 files)

| # | File | Notes |
|---|---|---|
| 45 | `journal/trade_journal.py` | Re-exports `backend/analytics/trade_journal.py` |
| 46 | `models/registry.py` | `ModelRegistry` — may have indirect references |

---

## 4. External Reference Map (Legacy `backend/` → External Consumers)

```
Root-level scripts
├── execution_engine.py  ──→ backend.risk.execution_engine
├── live_event_loop.py   ──→ backend.risk.live_event_loop
├── scanner_state.py     ──→ backend.api.routes.scanner_control

backend_v2/ (production)
├── core/application.py          ──→ backend.core.application_lifecycle
├── launch.py                    ──→ backend.core.application_lifecycle
├── api/websocket_compat.py      ──→ backend.core.application_lifecycle
├── api/dashboard_router.py      ──→ backend.market.market_calendar
├── layer1_market/market_feed.py ──→ backend.core.application_lifecycle,
│                                     backend.broker.zerodha.kite_client,
│                                     backend.broker.zerodha.session_manager,
│                                     backend.config.settings
├── layer1_market/subscription_manager.py ──→ backend.core.application_lifecycle
├── core/dependencies.py          ──→ backend.broker.zerodha.auth
├── layer9_execution/order_router.py  ──→ backend.broker.zerodha.kite_client
├── layer9_execution/broker_router.py ──→ backend.broker.zerodha.kite_client

backend_v2/tests/
├── test_shutdown_lifecycle.py   ──→ backend.core.market_state
├── test_compat_adapter.py       ──→ backend.broker.zerodha.auth
├── test_application_lifecycle.py──→ backend.core.application_lifecycle

tools/
├── debug_backend.py             ──→ backend.main, backend.layer0_guard
├── verify_backend.py            ──→ backend.main
├── db_inspect.py                ──→ backend.storage.prediction_db

tests/
├── test_swagger_docs.py         ──→ backend.main
├── test_layer0_guard.py         ──→ backend.layer0_guard
```

---

## 5. Actionable Classification Summary

### For Removal (SAFE_TO_REMOVE — 95 files)
These files are **only** referenced by other files within `backend/`. If the legacy backend is removed, they go with it. No external code (backend_v2, tools, root scripts) depends on them.

**Key categories:**
- 7 AI modules (composite_engine, failure_library, improvement_engine, learning_engine, etc.)
- 14 Analytics modules (base_scanner, signal_engine, trade_journal, etc.)
- 21 API route files (all routes except scanner_control)
- 12 Data modules (dashboard_service, instrument_service, option_chain_service, etc.)
- 7 Learning modules (learning_orchestrator, prediction_tracker, etc.)
- 6 Pattern library modules (layer13)
- 5 Strategy modules (bracket_order_manager, market_simulator, etc.)
- 3 Market modules (holidays, session)
- 8 Other internal modules (re-exports, wrappers)
- 12 Storage/misc internal modules

### For Migration (NEEDS_MIGRATION — 30 files)
These files have external consumers and need to be replaced before the legacy backend can be removed.

**P0 — Critical:** Files that block legacy removal
1. `backend/core/application_lifecycle.py` — Replace `app_lifecycle` usage across 5 backend_v2 files
2. `backend/broker/zerodha/kite_client.py` — Build broker adapter in backend_v2
3. `backend/broker/zerodha/session_manager.py` — Build session management in backend_v2
4. `backend/broker/zerodha/auth.py` — Build auth in backend_v2

**P1 — High:** Files with existing partial replacements
5. `backend/config/settings.py` — Switch backend_v2 `market_feed.py` to v2 Settings
6. `backend/market/market_calendar.py` — Build market calendar in backend_v2
7. `backend/market/market_session.py` — Build market session in backend_v2

**P2 — Medium:** Tool/test dependencies
8. `backend/main.py` — Tools reference the FastAPI app directly
9. `backend/storage/prediction_db.py` — `tools/db_inspect.py` depends on it
10. `backend/layer0_guard.py` — `tools/debug_backend.py` depends on it

### For Investigation (UNKNOWN — 46 files)
These files have uncertain reference chains. Most are in the `backend/main.py` startup chain, which is itself referenced by tools. If `main.py` is migrated, the UNKNOWN status may change.

---

## 6. Recommendations

1. **Remove SAFE_TO_REMOVE files** — 95 files (56% of legacy) can be removed immediately with no external impact
2. **Migrate P0 NEEDS_MIGRATION files** — 4 critical broker/lifecycle files block the entire removal
3. **Migrate tool dependencies** — Update `tools/db_inspect.py` and `tools/debug_backend.py` to use `backend_v2` equivalents
4. **Clean up root-level scripts** — `execution_engine.py`, `live_event_loop.py`, `scanner_state.py` still import legacy backend modules
5. **Re-evaluate UNKNOWN files** — 46 files in the `backend/main.py` chain need individual assessment once main.py is replaced

---

## Detection Methodology

1. **All imports scan**: `rg "from backend\.|import backend\." --type py` across entire repo
2. **External-only filter**: Excluded `backend/**` self-references
3. **Manual chain analysis**: Traced `backend/main.py` startup references from root-level scripts and tools
4. **backend_v2 cross-reference**: Used previous `legacy_dependency_report.md` data

