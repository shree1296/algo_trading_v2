# Market Intelligence — Implementation Plan

## Guiding Principle

Wire ONLY what exists. Do NOT invent runtime. Do NOT manufacture data.

For each widget:
- If backend owner EXISTS → wire it
- If backend owner is PARTIAL → wire what exists, document the gap
- If backend owner is MISSING → route returns NOT_IMPLEMENTED with ownership metadata

---

## Phase 1: Create MarketIntelligenceService (Projection Only)

**File**: `backend_v2/services/market_intelligence_service.py`

This service is a PURE PROJECTION. It NEVER computes, derives, or fabricates values.

### Read APIs

| Method | What It Does | Data Source |
|--------|-------------|-------------|
| `get_summary()` | Projects NIFTY, BANKNIFTY, VIX from live data; returns NOT_IMPLEMENTED for gaps | `market_status_service`, `market_state`, `analytics_service` |
| `get_breadth()` | Returns NOT_IMPLEMENTED (no BreadthEngine exists) | None |
| `get_regime()` | Returns NOT_IMPLEMENTED (no MarketRegimeEngine exists) | None |
| `get_sector_rotation()` | Returns NOT_IMPLEMENTED (no SectorRotationEngine exists) | None |
| `get_money_flow()` | Returns NOT_IMPLEMENTED (no MoneyFlowEngine exists) | None |
| `get_relative_strength()` | Returns NOT_IMPLEMENTED (no RelativeStrengthEngine exists) | None |
| `get_industry_ranking()` | Returns NOT_IMPLEMENTED (no IndustryRankingEngine exists) | None |
| `get_heatmap()` | Returns NOT_IMPLEMENTED (no HeatmapEngine exists) | None |
| `get_market_leaders()` | Returns NOT_IMPLEMENTED (no MarketLeadersEngine exists) | None |
| `get_commentary()` | Returns NOT_IMPLEMENTED (no MarketCommentaryEngine exists) | None |

### NOT_IMPLEMENTED Response Structure

```json
{
  "status": "NOT_IMPLEMENTED_RUNTIME",
  "widget": "MarketBreadth",
  "missing_engine": "BreadthEngine",
  "missing_runtime": "breadth_runtime",
  "missing_eventbus_event": "BREADTH_UPDATED_EVENT",
  "missing_service": "breadth_service",
  "production_ready": false,
  "timestamp": "2025-01-30T12:00:00Z"
}
```

### `get_summary()` Implementation (Wires Existing Data)

```python
def get_summary(self) -> dict:
    # Wire existing data sources
    nifty = self._get_nifty_ltp()       # From market_status_service
    banknifty = self._get_banknifty_ltp() # From market_status_service
    vix = self._get_vix()                # From market_state

    # Return NOT_IMPLEMENTED for gaps
    return {
        "nifty": nifty,
        "banknifty": banknifty,
        "vix": vix,
        "advanceDecline": NOT_IMPLEMENTED("BreadthEngine"),
        "marketRegime": NOT_IMPLEMENTED("MarketRegimeEngine"),
        "moneyFlow": NOT_IMPLEMENTED("MoneyFlowEngine"),
        "overallStrength": NOT_IMPLEMENTED("CompositeStrengthEngine"),
        "marketSentiment": NOT_IMPLEMENTED("SentimentEngine"),
        "timestamp": now_iso(),
    }
```

---

## Phase 2: Create MarketIntelligenceRouter

**File**: `backend_v2/api/market_intelligence_router.py`

Thin passthrough router. No business logic. No calculations.

| Endpoint | Method | Calls | Notes |
|----------|--------|-------|-------|
| `/api/v1/market/summary` | GET | `service.get_summary()` | Wires existing NIFTY/BANKNIFTY/VIX |
| `/api/v1/market/breadth` | GET | `service.get_breadth()` | Returns NOT_IMPLEMENTED |
| `/api/v1/market/regime` | GET | `service.get_regime()` | Returns NOT_IMPLEMENTED |
| `/api/v1/market/sector-rotation` | GET | `service.get_sector_rotation()` | Returns NOT_IMPLEMENTED |
| `/api/v1/market/money-flow` | GET | `service.get_money_flow()` | Returns NOT_IMPLEMENTED |
| `/api/v1/market/relative-strength` | GET | `service.get_relative_strength()` | Returns NOT_IMPLEMENTED |
| `/api/v1/market/industry-ranking` | GET | `service.get_industry_ranking()` | Returns NOT_IMPLEMENTED |
| `/api/v1/market/heatmap` | GET | `service.get_heatmap()` | Returns NOT_IMPLEMENTED |
| `/api/v1/market/leaders` | GET | `service.get_market_leaders()` | Returns NOT_IMPLEMENTED |
| `/api/v1/market/commentary` | GET | `service.get_commentary()` | Returns NOT_IMPLEMENTED |

---

## Phase 3: Wire into application.py

- Import `market_intelligence_service` from `backend_v2.services.market_intelligence_service`
- Import `market_intelligence_router` from `backend_v2.api.market_intelligence_router`
- Register `market_intelligence_service` in ServiceRegistry (lifespan startup)
- Call `market_intelligence_service.start()` / `stop()` in lifespan
- Include `router` with `app.include_router(market_intelligence_router, prefix="/api/v1")`

---

## Phase 4: Add Dependencies

**File**: `backend_v2/core/dependencies.py`

Add `get_market_intelligence_service()` dependency that returns the singleton.

---

## Phase 5: Add Runtime Debug Endpoint

**File**: `backend_v2/api/routes/runtime_debug.py`

Add `/debug/market-intelligence-runtime` that returns:
- Which engines exist
- Which engines are missing
- Service status

---

## Phase 6: Frontend Hook Updates

### Hook: `useMarketSummary.ts`
- Already calls `/api/v1/market/summary` ✅
- Handle `NOT_IMPLEMENTED_RUNTIME` response → show "--" for missing fields

### Hook: `useMarketBreadth.ts`
- Already calls `/api/v1/market/breadth` ✅
- Handle `NOT_IMPLEMENTED_RUNTIME` response → show "Unavailable"

### Hook: `useMarketRegime.ts`
- Already calls `/api/v1/market/regime` ✅
- Handle `NOT_IMPLEMENTED_RUNTIME` response → show "Unavailable"

### Hook: `useSectorRotation.ts`
- Already calls `/api/v1/market/sector-rotation` ✅
- Handle `NOT_IMPLEMENTED_RUNTIME` response → show empty list

### Hook: `useMoneyFlow.ts`
- Already calls `/api/v1/market/money-flow` ✅
- Handle `NOT_IMPLEMENTED_RUNTIME` response → show "Unavailable"

### Hook: `useRelativeStrength.ts`
- Already calls `/api/v1/market/relative-strength` ✅
- Handle `NOT_IMPLEMENTED_RUNTIME` response → show empty table

### Hook: `useIndustryRanking.ts`
- Already calls `/api/v1/market/industry-ranking` ✅
- Handle `NOT_IMPLEMENTED_RUNTIME` response → show empty table

### Hook: `useMarketHeatmap.ts`
- Already calls `/api/v1/market/heatmap` ✅
- Handle `NOT_IMPLEMENTED_RUNTIME` response → show empty heatmap

### Hook: `useMarketLeaders.ts`
- Already calls `/api/v1/market/leaders` ✅
- Handle `NOT_IMPLEMENTED_RUNTIME` response → show empty lists

### Hook: `useMarketCommentary.ts`
- Already calls `/api/v1/market/commentary` ✅
- Handle `NOT_IMPLEMENTED_RUNTIME` response → show "Commentary unavailable"

---

## Phase 7: Validation Models

**File**: `backend_v2/validation/validation_models.py`

Add to `API_DEFINITIONS`:
```python
{"endpoint": "/api/v1/market/summary", "method": "GET",
 "backend_owner": "MarketIntelligenceService", "expected_service": "market_intelligence_service",
 "expected_eventbus_event": "TICK_UPDATE_EVENT", "realtime": False, "polling": True, "websocket": False},
# ... 9 more endpoints
```

Add to `OWNERSHIP_DEFINITIONS`:
- MarketKPIBar fields (nifty, banknifty, vix → existing; others → NOT_IMPLEMENTED)
- MarketBreadth fields → NOT_IMPLEMENTED
- RegimeSummary fields → NOT_IMPLEMENTED
- SectorRotation fields → NOT_IMPLEMENTED
- MoneyFlow fields → NOT_IMPLEMENTED
- RelativeStrength fields → NOT_IMPLEMENTED
- IndustryRanking fields → NOT_IMPLEMENTED
- MarketHeatmap fields → NOT_IMPLEMENTED
- MarketLeaders fields → NOT_IMPLEMENTED
- MarketCommentary fields → NOT_IMPLEMENTED

---

## Phase 8: Frontend Component Updates

### MarketKPIBar.tsx
- Already shows NIFTY, BANKNIFTY, VIX, AD, Regime, Money Flow, Strength, Sentiment
- For fields returning `NOT_IMPLEMENTED_RUNTIME`: show "--" (already handled by `loading ? "..." : "--"`)
- Actually wired: NIFTY, BANKNIFTY, VIX
- Showing "--" for: AD, Regime, Money Flow, Strength, Sentiment (until engines built)

### MarketBreadth.tsx
- Already shows all 12 breadth fields
- When backend returns `NOT_IMPLEMENTED_RUNTIME`: show "Breadth unavailable" (already has error handling)
- Currently shows "Loading breadth..." → needs to handle NOT_IMPLEMENTED as error state

### RegimeSummary.tsx
- Already shows regime, confidence, duration, evidence
- When backend returns `NOT_IMPLEMENTED_RUNTIME`: show "Regime unavailable" (already has error handling)

### SectorRotation.tsx
- Already shows sector table with search/sort
- When backend returns `NOT_IMPLEMENTED_RUNTIME`: show "Sector rotation unavailable" (already has error handling)

### MoneyFlow.tsx
- Already shows money flow metrics
- When backend returns `NOT_IMPLEMENTED_RUNTIME`: show "Money flow unavailable" (already has error handling)

### RelativeStrength.tsx
- Already shows relative strength table
- When backend returns `NOT_IMPLEMENTED_RUNTIME`: show "Relative strength unavailable" (already has error handling)

### IndustryRanking.tsx
- Already shows industry ranking table
- When backend returns `NOT_IMPLEMENTED_RUNTIME`: show "Industry ranking unavailable" (already has error handling)

### MarketHeatmap.tsx
- Already shows heatmap
- When backend returns `NOT_IMPLEMENTED_RUNTIME`: show empty heatmap

### MarketLeaders.tsx
- Already shows market leaders
- When backend returns `NOT_IMPLEMENTED_RUNTIME`: show empty leaders

### MarketCommentary.tsx
- Already shows commentary
- When backend returns `NOT_IMPLEMENTED_RUNTIME`: show "Market commentary unavailable"

---

## Phase 9: Verification Script

**File**: `scripts/verify_market_intelligence_wiring.py`

Follows the `verify_portfolio_wiring.py` pattern:
1. Compile check for all modified backend files
2. Verify `dependencies.__all__` exposes `get_market_intelligence_service`
3. Verify `application.py` registers/starts/stops the service
4. Verify router has 10 endpoints
5. Verify service has 10 read APIs
6. Verify runtime_debug endpoint
7. Verify validation_models contains API and ownership definitions
8. Verify frontend hooks reference correct endpoints

---

## Phase 10: Generate Report

**File**: `MARKET_INTELLIGENCE_BACKEND_WIRING_REPORT.md`

Contains:
- Executive Summary
- 10 Workstreams with Wire Status
- File-by-File Change Log
- Widget Inventory Matrix
- Component Ownership Matrix
- Field Ownership Matrix
- EventBus Ownership Matrix
- Runtime Ownership Matrix
- API Ownership Matrix
- Hook Ownership Matrix
- Service Ownership Matrix
- Zerodha Data Lineage Matrix
- Frontend ↔ Backend Alignment Matrix
- Runtime Debug Verification Matrix
- Production Certification Checklist
- Remaining Gaps
- Production Readiness Score

---

## Production Readiness Scoring

| Widget | Ready? | Score | Notes |
|--------|--------|-------|-------|
| MarketKPIBar | ⚠️ Partial | 33% | NIFTY/BANKNIFTY/VIX wired; 5 fields missing |
| MarketBreadth | ❌ No | 0% | All 12 fields missing |
| RegimeSummary | ❌ No | 0% | All 7 fields missing |
| SectorRotation | ❌ No | 0% | All 9 fields missing |
| MoneyFlow | ❌ No | 0% | All 9 fields missing |
| RelativeStrength | ❌ No | 0% | All 8 fields missing |
| IndustryRanking | ❌ No | 0% | All 11 fields missing |
| MarketHeatmap | ❌ No | 0% | All 6 fields missing |
| MarketLeaders | ❌ No | 0% | All 6 fields missing |
| MarketCommentary | ❌ No | 0% | All 6 fields missing |
| **OVERALL** | ❌ | **3.6%** | 3 of 83 fields wired |

---

## Implementation Order

1. Phase 1: MarketIntelligenceService (projection layer)
2. Phase 2: MarketIntelligenceRouter (thin passthrough)
3. Phase 3: Wire into application.py
4. Phase 4: Add dependencies
5. Phase 5: Add runtime debug endpoint
6. Phase 6: Update frontend hooks to handle NOT_IMPLEMENTED_RUNTIME
7. Phase 7: Update validation models
8. Phase 8: Update frontend components
9. Phase 9: Verification script
10. Phase 10: Generate report

---

## Future Work (After This Implementation)

To reach 100% production readiness, these engines must be built:

1. **BreadthEngine** — Stock universe, advancers/decliners, 52W highs/lows, EMA crosses, gaps
2. **MarketRegimeEngine** — Trend detection, volatility regime, confidence, duration
3. **SectorRotationEngine** — Sector classification, momentum, ranking, status
4. **MoneyFlowEngine** — FII/DII data, institutional flow, sector flow
5. **CompositeStrengthEngine** — Aggregate breadth, regime, flow, sentiment
6. **RelativeStrengthEngine** — Industry RS computation
7. **IndustryRankingEngine** — Multi-factor industry scoring
8. **HeatmapEngine** — Stock aggregation by sector, treemap rendering values
9. **MarketLeadersEngine** — 52W high/low, intraday leaders, breakouts
10. **MarketCommentaryEngine** — Natural language market summary

Each engine should be built as a proper Layer-* module with:
- Dedicated runtime
- EventBus publisher
- Event subscriptions
- Normalized output contract
- Validation
- Error handling
- Production monitoring
