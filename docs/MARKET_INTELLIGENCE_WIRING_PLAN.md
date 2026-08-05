# Market Intelligence Backend Wiring Plan

## Analysis Summary

### What Exists (Frontend)
- `MarketIntelligencePage.tsx` — page shell with all 10 widgets
- `MarketKPIBar.tsx` — uses `useMarketSummary()` → calls `/api/v1/market/summary`
- `MarketBreadth.tsx` — uses `useMarketBreadth()` → calls `/api/v1/market/breadth`
- `RegimeSummary.tsx` — uses `useMarketRegime()` → calls `/api/v1/market/regime`
- `SectorRotation.tsx` — uses `useSectorRotation()` → calls `/api/v1/market/sector-rotation`
- `MoneyFlow.tsx` — uses `useMoneyFlow()` → calls `/api/v1/market/money-flow`
- `RelativeStrength.tsx` — uses `useRelativeStrength()` → calls `/api/v1/market/relative-strength`
- `IndustryRanking.tsx` — uses `useIndustryRanking()` → calls `/api/v1/market/industry-ranking`
- `MarketHeatmap.tsx` — uses `useMarketHeatmap()` → calls `/api/v1/market/heatmap`
- `MarketLeaders.tsx` — uses `useMarketLeaders()` → calls `/api/v1/market/leaders`
- `MarketCommentary.tsx` — uses `useMarketCommentary()` → calls `/api/v1/market/commentary`
- `services/marketApi.ts` — API client targeting `/api/v1/market/*`
- `types/market.ts` — TypeScript interfaces for all 10 widgets
- All hooks use `usePolling` (polling-based, not WebSocket)

### What Exists (Backend)
- `MarketCache` → `get_all_quotes()`, `get_quote()`, `get_symbols()`
- `MarketStatusService` → `get_market_status()` (NIFTY, BANKNIFTY, VIX)
- `LIVE_QUOTES` / `LAST_KNOWN_QUOTES` → tick data
- `EventBus` → `publish()`, `subscribe()`
- `GLOBAL_STATE` → `vix` value
- `market_status_service` → singleton with index quotes
- `FeatureEngine` → `_compute_market_features()` (regime, sentiment)
- `BrainScoreEngine` → regime detection
- `MarketMemorySummary` → sector/industry memory summaries
- **NEW: `BreadthEngine`** → `compute()` (advancers, decliners, EMA, 52w, gaps)
- **NEW: `BreadthManager`** → EventBus integration
- **NEW: `BreadthRuntime`** → lifecycle wrapper
- **NEW: `PriceHistoryStore`** → per-symbol price history

### What Does NOT Exist (Backend — documented as gaps)
- No dedicated `MarketIntelligenceService` (must be created)
- No dedicated `MarketRegimeEngine` (uses FeatureEngine/BrainScoreEngine indirectly)
- No dedicated `SectorRotationEngine` (no sector classification data)
- No dedicated `MoneyFlowEngine` (no FII/DII data source)
- No dedicated `RelativeStrengthEngine` (no index comparison)
- No dedicated `IndustryRankingEngine` (no industry classification)
- No dedicated `HeatmapEngine` (no sector aggregation)
- No dedicated `MarketLeadersEngine` (no 52-week high/low tracking system)
- No dedicated `MarketCommentaryEngine` (no AI commentary generation)

## Plan

### Phase 1: Market Intelligence Router
Create `backend_v2/api/market_intelligence_router.py` with endpoints for all 10 widgets.
Each endpoint reads from existing backend caches/services and returns frontend contract.

### Phase 2: Market Intelligence Service
Create `backend_v2/services/market_intelligence_service.py` that:
- Reads from `MarketCache`, `MarketStatusService`, `MarketState`
- Uses `BreadthEngine` for breadth computation
- Uses `FeatureEngine` for regime/sentiment
- Aggregates data into frontend contracts

### Phase 3: Application Integration
Update `backend_v2/core/application.py` to:
- Register the new router
- Register `BreadthRuntime` in lifecycle
- Register `MarketIntelligenceService` in lifecycle

### Phase 4: Runtime Debug
Add `market-intelligence-runtime` debug endpoint for certification.

### Phase 5: Validation
Create validation scripts and production certification report.

### Phase 6: Documentation
Generate `MARKET_INTELLIGENCE_BACKEND_WIRING_REPORT.md` with all matrices.
