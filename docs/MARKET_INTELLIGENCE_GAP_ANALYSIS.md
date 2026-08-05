# Market Intelligence — Production Gap Analysis

## Methodology

For each widget, we trace the full ownership chain:
```
UI Component → Hook → API → Router → Service → Runtime → EventBus → Engine → Market Feed
```

If any link in the chain is missing, it is documented as a production gap.

---

## Workstream 1: Market Summary KPI Bar

### Gap 1.1 — Advance/Decline (Advancers, Decliners, Ratio)
- **Missing Engine**: BreadthEngine
- **Missing Runtime**: breadth_runtime
- **Missing EventBus Events**: BREADTH_UPDATED_EVENT
- **Missing Service**: breadth_service
- **Missing API**: No `/api/v1/market/breadth` producer
- **Impact**: KPI Bar shows "Adv/Dec" metric with no data source
- **Remediation**: Implement BreadthEngine that scans all listed stocks, classifies advancers/decliners, publishes BREADTH_UPDATED_EVENT

### Gap 1.2 — Market Regime (label)
- **Existing Partial**: `analytics_service.get_dashboard_summary()` returns `"regime"` from `expiry_state` (always "STABLE")
- **Missing**: Dedicated MarketRegimeEngine with trend detection, volatility classification, confidence scoring, supporting evidence
- **Missing EventBus Events**: MARKET_REGIME_EVENT (exists as subscribed event, but no dedicated publisher)
- **Impact**: Regime label is always "STABLE" — not useful for trading decisions
- **Remediation**: Implement MarketRegimeEngine with ADX, RSI, volatility detection

### Gap 1.3 — Money Flow
- **Missing Engine**: MoneyFlowEngine
- **Missing Runtime**: money_flow_runtime
- **Missing EventBus Events**: MONEY_FLOW_UPDATED_EVENT
- **Missing Service**: money_flow_service
- **Impact**: KPI Bar shows "Money Flow" metric with no data source
- **Remediation**: Implement MoneyFlowEngine with FII/DII data ingestion, institutional flow calculation, sector flow aggregation

### Gap 1.4 — Overall Strength
- **Missing Engine**: CompositeStrengthEngine
- **Missing Runtime**: strength_runtime  
- **Missing EventBus Events**: STRENGTH_UPDATED_EVENT
- **Impact**: KPI Bar shows "Strength" metric with no data source
- **Remediation**: Implement StrengthEngine that composites breadth, regime, money flow, and sentiment into a single score

### Gap 1.5 — Market Sentiment (full)
- **Existing Partial**: `analytics_service` has PCR-based sentiment (neutral/bullish/bearish)
- **Missing**: Comprehensive sentiment engine that considers FII/DII flow, futures OI, options activity, and breadth
- **Impact**: Sentiment is PCR-only, not multi-factor
- **Remediation**: Enhance sentiment engine to aggregate multiple signals

### ✅ Existing: NIFTY, BANKNIFTY, VIX
- **Owner**: `market_status_service` (index LTP from live feed)
- **Owner**: `market_state` (VIX from INDIA VIX token)
- **Status**: Production-ready, no gaps

---

## Workstream 2: Market Breadth

### Gap 2.1 — All 12 Breadth Fields
- **Missing Engine**: BreadthEngine
- **Missing Runtime**: breadth_runtime
- **Missing EventBus Events**: BREADTH_UPDATED_EVENT, BREADTH_SNAPSHOT_EVENT
- **Missing Service**: breadth_service
- **Missing API**: `/api/v1/market/breadth` has no backend producer
- **Missing Data**: 
  - No universe of NSE stocks loaded
  - No daily price history for 52W high/low computation
  - No EMA computation infrastructure
  - No gap-up/gap-down detection
- **Impact**: Entire MarketBreadth widget has no data source
- **Remediation**: Build complete BreadthEngine:
  1. Load NSE equity universe (instrument tokens)
  2. Subscribe to TICK_UPDATE_EVENT for all equities
  3. Maintain daily OHLC history
  4. Compute advancers/decliners, 52W highs/lows, EMA cross counts, gap detection
  5. Publish BREADTH_UPDATED_EVENT every 60s
  6. Create breadth_service projection
  7. Create breadth_router

---

## Workstream 3: Market Regime

### Gap 3.1 — Regime Detection (Trending, Range, Volatile, etc.)
- **Missing Engine**: MarketRegimeEngine
- **Missing Runtime**: regime_runtime
- **Missing EventBus Events**: MARKET_REGIME_EVENT (subscribed to but not published by a dedicated engine)
- **Missing Service**: regime_service
- **Missing API**: `/api/v1/market/regime` has no backend producer
- **Missing Data**:
  - No ADX/trend strength computation
  - No volatility regime detection (HV percentile, IV percentile)
  - No momentum computation (RSI, ROC)
  - No regime duration tracking
  - No supporting evidence accumulation
- **Impact**: Entire RegimeSummary widget has no data source
- **Remediation**: Build complete MarketRegimeEngine:
  1. Compute NIFTY/BANKNIFTY daily returns, ADX, RSI, Bollinger Bands
  2. Classify regime: Trending, Range, Volatile, Low Volatility, Breakout, Distribution, Accumulation, Expansion, Compression
  3. Track regime duration and confidence
  4. Publish MARKET_REGIME_EVENT with full evidence payload
  5. Create regime_service projection
  6. Create regime_router

### Gap 3.2 — Trend Strength
- **Missing**: ADX computation, trend strength metric
- **Remediation**: Part of MarketRegimeEngine

### Gap 3.3 — Volatility
- **Missing**: HV computation, IV percentile, volatility regime classification
- **Remediation**: Part of MarketRegimeEngine

### Gap 3.4 — Momentum
- **Missing**: RSI, ROC, momentum score
- **Remediation**: Part of MarketRegimeEngine

---

## Workstream 4: Sector Rotation

### Gap 4.1 — All 9 Sector Rotation Fields
- **Missing Engine**: SectorRotationEngine
- **Missing Runtime**: sector_rotation_runtime
- **Missing EventBus Events**: SECTOR_ROTATION_UPDATED_EVENT
- **Missing Service**: sector_rotation_service
- **Missing API**: `/api/v1/market/sector-rotation` has no backend producer
- **Missing Data**:
  - No sector classification (GICS/NSE sector mapping for stocks)
  - No per-sector price aggregation
  - No sector momentum computation
  - No sector ranking algorithm
  - No rotation status classification (Strong/Improving/Neutral/Weakening)
  - No institutional flow per sector
- **Impact**: Entire SectorRotation widget has no data source
- **Remediation**: Build complete SectorRotationEngine:
  1. Load sector classification mapping (stock → sector)
  2. Aggregate stock prices into sector indices
  3. Compute sector daily returns, momentum, relative strength
  4. Classify rotation status
  5. Rank sectors
  6. Publish SECTOR_ROTATION_UPDATED_EVENT
  7. Create sector_rotation_service
  8. Create sector_rotation_router

---

## Workstream 5: Money Flow

### Gap 5.1 — All 9 Money Flow Fields
- **Missing Engine**: MoneyFlowEngine
- **Missing Runtime**: money_flow_runtime
- **Missing EventBus Events**: MONEY_FLOW_UPDATED_EVENT
- **Missing Service**: money_flow_service
- **Missing API**: `/api/v1/market/money-flow` has no backend producer
- **Missing Data**:
  - No FII/DII data source (NSE bulk deal data, FII statistics)
  - No institutional flow computation
  - No retail flow computation
  - No sector-level flow aggregation
  - No volume surge detection
  - No capital rotation metric
- **Impact**: Entire MoneyFlow widget has no data source
- **Remediation**: Build complete MoneyFlowEngine:
  1. Ingest FII/DII data from NSE
  2. Classify trades as institutional vs retail
  3. Compute net buyers/sellers
  4. Aggregate flow by sector
  5. Detect volume surges
  6. Compute capital rotation
  7. Publish MONEY_FLOW_UPDATED_EVENT
  8. Create money_flow_service
  9. Create money_flow_router

---

## Workstream 6: Relative Strength

### Gap 6.1 — All 8 Relative Strength Fields
- **Missing Engine**: RelativeStrengthEngine
- **Missing Runtime**: relative_strength_runtime
- **Missing EventBus Events**: RELATIVE_STRENGTH_UPDATED_EVENT
- **Missing Service**: relative_strength_service
- **Missing API**: `/api/v1/market/relative-strength` has no backend producer
- **Missing Data**:
  - No industry classification
  - No industry price aggregation
  - No RS computation (ratio of industry return to benchmark return)
- **Impact**: Entire RelativeStrength widget has no data source
- **Remediation**: Build complete RelativeStrengthEngine:
  1. Load industry classification
  2. Aggregate industry prices
  3. Compute RS = (industry return) / (benchmark return) over multiple periods
  4. Rank industries by RS
  5. Publish RELATIVE_STRENGTH_UPDATED_EVENT
  6. Create relative_strength_service
  7. Create relative_strength_router

---

## Workstream 7: Industry Ranking

### Gap 7.1 — All 11 Industry Ranking Fields
- **Missing Engine**: IndustryRankingEngine
- **Missing Runtime**: industry_ranking_runtime
- **Missing EventBus Events**: INDUSTRY_RANKING_UPDATED_EVENT
- **Missing Service**: industry_ranking_service
- **Missing API**: `/api/v1/market/industry-ranking` has no backend producer
- **Missing Data**:
  - No industry classification
  - No market cap data
  - No multi-timeframe return computation (daily, weekly, monthly)
  - No industry breadth
  - No industry money flow
  - No rating system (A/B/C/D/E)
- **Impact**: Entire IndustryRanking widget has no data source
- **Remediation**: Build complete IndustryRankingEngine:
  1. Load industry classification with market cap
  2. Compute daily/weekly/monthly returns per industry
  3. Compute RS, momentum, breadth, money flow per industry
  4. Assign rating (A/B/C/D/E) based on composite score
  5. Publish INDUSTRY_RANKING_UPDATED_EVENT
  6. Create industry_ranking_service
  7. Create industry_ranking_router

---

## Workstream 8: Market Heatmap

### Gap 8.1 — All 6 Heatmap Fields
- **Missing Engine**: HeatmapEngine
- **Missing Runtime**: heatmap_runtime
- **Missing EventBus Events**: HEATMAP_UPDATED_EVENT
- **Missing Service**: heatmap_service
- **Missing API**: `/api/v1/market/heatmap` has no backend producer
- **Missing Data**:
  - No stock universe with sector classification
  - No market cap data
  - No daily change computation per stock
  - No color computation (heatmap rendering values)
- **Impact**: Entire MarketHeatmap widget has no data source
- **Remediation**: Build complete HeatmapEngine:
  1. Load stock universe with sector and market cap
  2. Subscribe to TICK_UPDATE_EVENT for all stocks
  3. Compute daily change per stock
  4. Aggregate by sector for treemap
  5. Compute color = green/red based on change magnitude
  6. Publish HEATMAP_UPDATED_EVENT
  7. Create heatmap_service
  8. Create heatmap_router

---

## Workstream 9: Market Leaders

### Gap 9.1 — All 6 Market Leaders Fields
- **Missing Engine**: MarketLeadersEngine
- **Missing Runtime**: market_leaders_runtime
- **Missing EventBus Events**: MARKET_LEADERS_UPDATED_EVENT
- **Missing Service**: market_leaders_service
- **Missing API**: `/api/v1/market/leaders` has no backend producer
- **Missing Data**:
  - No 52-week high/low tracker
  - No intraday high/low tracker
  - No breakout/breakdown detection
- **Impact**: Entire MarketLeaders widget has no data source
- **Remediation**: Build complete MarketLeadersEngine:
  1. Track 52-week highs/lows for all stocks
  2. Track intraday highs/lows
  3. Detect strong breakouts (volume + price)
  4. Publish MARKET_LEADERS_UPDATED_EVENT
  5. Create market_leaders_service
  6. Create market_leaders_router

---

## Workstream 10: Market Commentary

### Gap 10.1 — AI Commentary
- **Missing Engine**: MarketCommentaryEngine
- **Missing Engine**: ExplainabilityEngine (exists but for individual trade decisions, not market-wide)
- **Missing Runtime**: market_commentary_runtime
- **Missing EventBus Events**: MARKET_COMMENTARY_UPDATED_EVENT
- **Missing Service**: market_commentary_service
- **Missing API**: `/api/v1/market/commentary` has no backend producer
- **Missing Data**:
  - No market-wide summary generation
  - No sector highlights aggregation
  - No money flow narrative
  - No breadth analysis narrative
  - No market outlook generation
- **Impact**: Entire MarketCommentary widget has no data source
- **Remediation**: Build MarketCommentaryEngine that:
  1. Aggregates all market intelligence data (breadth, regime, money flow, sector rotation)
  2. Generates natural language summaries using template-based or LLM-based approach
  3. Publish MARKET_COMMENTARY_UPDATED_EVENT
  4. Create market_commentary_service
  5. Create market_commentary_router

---

## Summary of Missing Runtime Components

| # | Missing Engine | Missing Runtime | Missing EventBus Events | Missing Service | Missing API | Widgets Affected |
|---|---------------|-----------------|------------------------|----------------|-------------|------------------|
| 1 | BreadthEngine | breadth_runtime | BREADTH_UPDATED_EVENT | breadth_service | `/api/v1/market/breadth` | KPI Bar, Breadth |
| 2 | MarketRegimeEngine | regime_runtime | MARKET_REGIME_EVENT | regime_service | `/api/v1/market/regime` | KPI Bar, Regime |
| 3 | SectorRotationEngine | sector_rotation_runtime | SECTOR_ROTATION_UPDATED_EVENT | sector_rotation_service | `/api/v1/market/sector-rotation` | Sector Rotation |
| 4 | MoneyFlowEngine | money_flow_runtime | MONEY_FLOW_UPDATED_EVENT | money_flow_service | `/api/v1/market/money-flow` | KPI Bar, Money Flow |
| 5 | CompositeStrengthEngine | strength_runtime | STRENGTH_UPDATED_EVENT | strength_service | (part of summary) | KPI Bar |
| 6 | RelativeStrengthEngine | relative_strength_runtime | RELATIVE_STRENGTH_UPDATED_EVENT | relative_strength_service | `/api/v1/market/relative-strength` | Relative Strength |
| 7 | IndustryRankingEngine | industry_ranking_runtime | INDUSTRY_RANKING_UPDATED_EVENT | industry_ranking_service | `/api/v1/market/industry-ranking` | Industry Ranking |
| 8 | HeatmapEngine | heatmap_runtime | HEATMAP_UPDATED_EVENT | heatmap_service | `/api/v1/market/heatmap` | Heatmap |
| 9 | MarketLeadersEngine | market_leaders_runtime | MARKET_LEADERS_UPDATED_EVENT | market_leaders_service | `/api/v1/market/leaders` | Market Leaders |
| 10 | MarketCommentaryEngine | market_commentary_runtime | MARKET_COMMENTARY_UPDATED_EVENT | market_commentary_service | `/api/v1/market/commentary` | Commentary |

## Existing Infrastructure That Can Be Wired Today

| Component | Owner | Can Wire? | Notes |
|-----------|-------|-----------|-------|
| NIFTY LTP | `market_status_service` | ✅ Yes | Already available via `/dashboard/market` |
| BANKNIFTY LTP | `market_status_service` | ✅ Yes | Already available via `/dashboard/market` |
| VIX | `market_state` | ✅ Yes | Available via `GLOBAL_STATE` |
| Sentiment (PCR) | `analytics_service` | ⚠️ Partial | PCR-only, not multi-factor |
| Regime (expiry_state) | `analytics_service` | ⚠️ Partial | Always "STABLE" — not useful |

## Production Readiness Assessment

**Only 3 of 83 fields (3.6%) have a production-ready backend owner today.**

The Market Intelligence Page cannot be certified as production-ready without implementing 9 missing engines, 9 missing runtimes, 9 missing services, 9 missing routers, and 9 missing sets of EventBus events.
