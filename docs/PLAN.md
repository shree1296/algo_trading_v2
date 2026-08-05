# Market Intelligence Page — Backend/Frontend Wiring Plan

## Information Gathered

### Backend (Existing)
- **Workstreams 1-3 (Market Summary, Breadth, Regime):**
  - `backend_v2/market_intelligence/` — BreadthEngine, BreadthManager, BreadthRuntime, RegimeEngine, RegimeManager, RegimeRuntime, PriceHistoryStore
  - `backend_v2/core/contracts/` — MarketBreadthSnapshot, MarketRegimeSnapshot, MarketSummarySnapshot
  - `backend_v2/services/market_intelligence_service.py` — Projection service (subscribes to BREADTH_UPDATED_EVENT, REGIME_UPDATED_EVENT, TICK_UPDATE_EVENT)
  - `backend_v2/api/market_intelligence_router.py` — 10 endpoints (/summary, /breadth, /regime implemented; 7 others return NOT_IMPLEMENTED_RUNTIME)
  - `backend_v2/core/application.py` — Router included, MI service started/stopped

- **Workstreams 4-10:** No backend engines exist for sector rotation, money flow, relative strength, industry ranking, heatmap, market leaders, market commentary

### Frontend (All Existing)
- `frontend/src/market_intelligence/` — All 10 components, hooks, service, types
- All hooks use `usePolling` (HTTP polling every N seconds)
- 3 components have frontend sorting: SectorRotation, RelativeStrength, IndustryRanking

### Critical Bugs Found

1. **EventBus callback signature mismatch (BLOCKER):**  
   `market_feed` publishes `TICK_UPDATE_EVENT` with **kwargs** (`symbol=..., ltp=...`), but `BreadthManager._on_tick(self, payload)` and `RegimeManager._on_tick(self, payload)` expect a single positional `payload` argument.  
   → Tick data never reaches breadth/regime engines. Breadth/regime will never compute.

2. **BreadthRuntime/RegimeRuntime never started (BLOCKER):**  
   Neither `breadth_runtime` nor `regime_runtime` are registered in ServiceRegistry or started in lifespan.  
   → `BreadthManager.initialize()` and `RegimeManager.initialize()` never called. No EventBus subscriptions registered.

3. **API contract snake_case vs camelCase:**  
   `MarketBreadthSnapshot.to_dict()` returns `snake_case` keys (e.g., `advance_decline_ratio`, `new_highs_52w`), but frontend types/API responses expect `camelCase` (e.g., `advanceDeclineRatio`, `newHighs52w`).  
   → Frontend receives empty/undefined values.

4. **Frontend calculates overallStrength:**  
   `MarketIntelligenceService.get_summary()` computes `overall_strength = round((regime_conf * 0.5 + breadth_score * 0.5), 1)` — violates the "no frontend-derived metrics" rule.

5. **Frontend sorting (3 components):** Violates "no frontend sorting" rule.

6. **No realtime WebSocket for MI widgets:** Only HTTP polling. No dedicated MI WebSocket for breadth/regime/sector updates.

7. **Workstreams 4-10:** No backend engines exist. Documented as production gaps.

---

## Plan

### Workstream 1: Market Summary KPI Bar (FIX BUGS)

**Files to modify:**
- `backend_v2/core/application.py` — Register breadth_runtime and regime_runtime in ServiceRegistry; start them in lifespan
- `backend_v2/market_intelligence/breadth_manager.py` — Fix `_on_tick` signature to accept **kwargs
- `backend_v2/market_intelligence/regime_manager.py` — Fix `_on_tick` signature to accept **kwargs
- `backend_v2/services/market_intelligence_service.py` — Remove overallStrength calculation; let it be None until backend engine provides it
- `backend_v2/api/market_intelligence_router.py` — Add camelCase field mapping in summary endpoint

**API contract fix:**
- `backend_v2/core/contracts/market_breadth.py` — Add `to_camel_case_dict()` method
- `backend_v2/core/contracts/market_regime.py` — Add `to_camel_case_dict()` method
- `backend_v2/core/contracts/market_summary.py` — Add `to_camel_case_dict()` method

### Workstream 2: Market Breadth (FIX BUGS + CAMELCASE)

**Files to modify:**
- `backend_v2/api/market_intelligence_router.py` — Map breadth response to camelCase
- `backend_v2/services/market_intelligence_service.py` — Return camelCase keys

### Workstream 3: Market Regime (FIX BUGS + CAMELCASE)

**Files to modify:**
- `backend_v2/api/market_intelligence_router.py` — Map regime response to camelCase
- `backend_v2/services/market_intelligence_service.py` — Return camelCase keys

### Workstreams 4-10: Document as Production Gaps

**Files to modify:**
- No engines exist. Document as gaps in the report.

### Frontend Changes:

**Files to modify:**
- `frontend/src/market_intelligence/components/SectorRotation/SectorRotation.tsx` — Remove frontend sorting; use backend-supplied order
- `frontend/src/market_intelligence/components/RelativeStrength/RelativeStrength.tsx` — Remove frontend sorting; use backend-supplied order
- `frontend/src/market_intelligence/components/IndustryRanking/IndustryRanking.tsx` — Remove frontend sorting; use backend-supplied order

### Deliverable:

- `MARKET_INTELLIGENCE_BACKEND_WIRING_REPORT.md` — Comprehensive report with all matrices

### Dependent Files to be edited:
1. `backend_v2/core/application.py`
2. `backend_v2/market_intelligence/breadth_manager.py`
3. `backend_v2/market_intelligence/regime_manager.py`
4. `backend_v2/services/market_intelligence_service.py`
5. `backend_v2/api/market_intelligence_router.py`
6. `backend_v2/core/contracts/market_breadth.py`
7. `backend_v2/core/contracts/market_regime.py`
8. `backend_v2/core/contracts/market_summary.py`
9. `frontend/src/market_intelligence/components/SectorRotation/SectorRotation.tsx`
10. `frontend/src/market_intelligence/components/RelativeStrength/RelativeStrength.tsx`
11. `frontend/src/market_intelligence/components/IndustryRanking/IndustryRanking.tsx`

### Followup steps:
1. Verify all Python files compile
2. Verify FastAPI server starts without errors
3. Verify API endpoints return correct camelCase responses
4. Verify frontend components render correctly with backend data
5. Generate the final MARKEDOWN report

### Gaps that cannot be fixed (no backend engines):
- Sector Rotation (Workstream 4)
- Money Flow (Workstream 5)
- Relative Strength (Workstream 6)
- Industry Ranking (Workstream 7)
- Market Heatmap (Workstream 8)
- Market Leaders (Workstream 9)
- Market Commentary (Workstream 10)
