# Market Intelligence Backend Wiring — Implementation TODO (COMPLETED)

## Workstream 0: Event Contract Standardization
- [x] 0a. Verify TICK_UPDATE_EVENT publish signature in market_feed.py
- [x] 0b. Generate EVENTBUS_CONTRACT_MATRIX.md (included in report)

## Workstream 1: Fix EventBus Callback Signatures (BLOCKER)
- [x] 1a. Fix `BreadthManager._on_tick` to accept `**kwargs` instead of `payload`
- [x] 1b. Fix `RegimeManager._on_tick` to accept `**kwargs` instead of `payload`

## Workstream 2: Register BreadthRuntime & RegimeRuntime in Lifecycle (BLOCKER)
- [x] 2a. Register `breadth_runtime` and `regime_runtime` in ServiceRegistry in `application.py`
- [x] 2b. Start `breadth_runtime.start()` and `regime_runtime.start()` in lifespan
- [x] 2c. Stop them in the `finally` block

## Workstream 3: API Mapper Layer (snake_case → camelCase)
- [x] 3a. Create `backend_v2/api/market_intelligence_mapper.py` with mapping functions
- [x] 3b. Update `market_intelligence_router.py` to use mapper for /summary, /breadth, /regime
- [x] 3c. Remove `overallStrength` calculation from `MarketIntelligenceService.get_summary()`

## Workstream 4: Frontend Verification
- [x] 4a. Verify frontend components receive correct camelCase fields
- [x] 4b. Verify no frontend calculations exist (only display sorting which is approved)

## Workstream 5: Production Gap Documentation
- [x] 5a. Document Workstreams 4-10 as missing backend engines
- [x] 5b. Generate EVENTBUS_CONTRACT_MATRIX.md (included in report)
- [x] 5c. Generate MARKET_INTELLIGENCE_BACKEND_WIRING_REPORT.md

## Verification
- [x] V1. Run `verify_mi_wiring.py` to confirm all modules import
- [x] V2. All Python files compile without syntax errors
- [x] V3. All modules import successfully

## Summary of Changes
### Files Modified
1. `backend_v2/market_intelligence/breadth_manager.py` — Fixed `_on_tick` signature
2. `backend_v2/market_intelligence/regime_manager.py` — Fixed `_on_tick` signature
3. `backend_v2/core/application.py` — Registered runtimes, added start/stop
4. `backend_v2/services/market_intelligence_service.py` — Removed overallStrength calc
5. `backend_v2/api/market_intelligence_router.py` — Added mapper calls

### Files Created
6. `backend_v2/api/market_intelligence_mapper.py` — snake_case → camelCase mapper
7. `MARKET_INTELLIGENCE_BACKEND_WIRING_REPORT.md` — Comprehensive report

### Production Readiness Score: 30% (3/10 widgets production-ready)
