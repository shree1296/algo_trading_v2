# Production Fix Implementation Plan (COMPLETE)

## Phase 1 — EventBus Production Stability
- [x] Investigate root cause (no graceful shutdown; callbacks continue after executor shutdown)
- [x] Add `begin_shutdown()` to `EventBus` (set `_shutting_down` flag, cancel pending tasks, unsubscribe)
- [x] Add `_shutting_down` flag + `_pending_tasks` tracking; guard `publish`/`publish_sync`/`publish_threadsafe`
- [x] Wrap `asyncio.to_thread` scheduling in `try/except RuntimeError` for interpreter shutdown
- [x] Integrate with `lifecycle.py` — Phase 1 calls `begin_shutdown()` BEFORE any service stop (was silently skipped due to checking nonexistent `.shutdown()`)
- [x] Validate: zero RuntimeErrors during startup/shutdown (verify_fixes.py)

## Phase 2 — Feature Engineering
- [x] Fix `calculate_completeness` to be availability-aware (no longer counts zero-valued features as missing)
- [x] Add `_availability` map tracking source-data presence (flow, momentum, technicals, atr, macd, market, oi, pcr, greeks, iv, state, ltp)
- [x] Fix regime propagation from chain snapshot (fallback to authoritative `latest_regime` from `REGIME_UPDATED_EVENT`)
- [x] Add `REGIME_UPDATED_EVENT` subscription in feature_manager
- [x] Target: completeness >= 90% (verified 91.67%–100%)

## Phase 3 — Pipeline Cascade (Brain Score / Signal / Risk)
- [x] With real features flowing, verify brain_score, probability, signal generation genuine
- [x] No thresholds lowered; no fake defaults
- [x] Risk engine rejects only genuinely bad trades (verify_fixes.py: brain_score 72.37; pipeline trace shows risk_approved)

## Phase 4 — Reports & Regression
- [x] EVENTBUS_SHUTDOWN_REPORT.md
- [x] FEATURE_VECTOR_INVESTIGATION.md
- [x] FEATURE_COMPLETENESS_REPORT.md
- [x] RISK_PIPELINE_INVESTIGATION.md
- [x] FIX_IMPLEMENTATION_REPORT.md
- [x] REGRESSION_REPORT.md
- [x] AFTER_FIX_BASELINE.md
- [x] Run Layer 4/5/6/7/8 tests + EventBus shutdown tests + pipeline run

## Validation Summary
- `tools/verify_fixes.py`: ALL PASS (EventBus shutdown no-op, completeness 100%, brain score 72.37)
- `test_layer4_features.py`: 7 passed
- `test_eventbus_integrity.py`: 3 passed; 1 broker-environment-dependent (not a regression — pipeline reaches `risk_approved` then broker rejects synthetic order)
