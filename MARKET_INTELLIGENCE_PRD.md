# Market Intelligence — Product Requirements Document

**Status:** Reverse-Engineered from the production Market Intelligence page mockup
**Page Identity:** This is **NOT** a monitoring page and **NOT** a charting page.
**Core Question:** *"How does the AI currently understand the market, and why?"*

The entire page is a **read-model of the AI's market cognition**. Every widget is a
single-owner projection of an authoritative backend engine's output. The page must
never compute, derive, rank, or narrate — it must only **render** what the engines
concluded.

---

# 0. Page Architecture Principles (applies to every widget)

| Principle | Definition |
|-----------|-----------|
| **Single Ownership** | Every tile is owned by exactly ONE approved engine. No widget is assembled from multiple engines showing independent conclusions without a defined synthesis owner. |
| **Projection-Only** | The page reads authoritative engine snapshots. It never calculates metrics, derives values, ranks, sorts, or generates commentary. |
| **Backend Ranking** | All ranks (sector, industry, relative strength, leaders) are assigned by the owning engine. The page must NOT re-rank. |
| **Cost of Truth** | A widget shows "the AI understood X" only after its owning engine has completed a computation cycle. Until then it shows a defined empty/loading state — never fabricated data. |
| **Event-Driven Freshness** | Widgets update when their engine emits an update event. The page subscribes to a refresh event and re-reads the projection. |

## Approved Owner Registry (mapped to real backend modules)

| PRD Owner | Real Backend Engine/Module |
|-----------|---------------------------|
| Market Data Engine | `layer1_market` (MarketStatusService, MarketState/GLOBAL_STATE, MarketFeed) |
| Feature Engineering | `layer4_features` (FeatureEngine, FeatureService, FeatureStore) |
| Scanner Engine | `layer5_scanners` (ScannerRegistry, ScannerManager) |
| Probability Engine | `layer6_probability` (ProbabilityEngine, BrainScoreEngine, ConfidenceEngine, ScoringEngine) |
| Brain AI | `layer7_signals` / `layer6_probability` brain-score path |
| Risk Engine | `layer8_risk` (RiskEngine, PositionSizer, StoplossEngine, LiquidityFilter) |
| Portfolio Engine | `layer18_portfolio` (PortfolioEngine, ExposureEngine, CorrelationEngine) |
| Learning Engine | `layer14_learning` |
| Execution Engine | `layer9_execution` (ExecutionEngine, OrderManager) |
| Monitoring Engine | `layer23_monitoring` |
| Capital Allocation Engine | `layer19_capital` (CapitalAllocator, KellyOptimizer) |
| **Strategy Engine** | `market_intelligence` (BreadthEngine, MarketRegimeEngine, SectorRotationEngine, MoneyFlowEngine, RelativeStrengthEngine, IndustryRankingEngine, HeatmapEngine, MarketLeadersEngine, MarketCommentaryEngine, CompositeStrengthEngine) |

> **Design note.** The page's 10 live widgets are all owned by engines under the
> `market_intelligence` module (the "Market Strategy / Intelligence" family). The
> PRD below maps each widget to the closest approved owner and names the concrete
> engine that produces its data.

---

# SECTION 1 — Market Overview

**Purpose of the section.** Establish the top-down state of the market in one glance:
the level, the volatility backdrop, the regime, the trend, momentum, sentiment,
liquidity, breadth, sector rotation, and correlation. It answers: *"What kind of
market is the AI seeing right now?"*
This is the **first-class cognitive layer** — the trader reads this before any
symbol-level decision. Decisions it supports: regime-appropriate strategy selection,
risk-appetite calibration, and whether to trade at all.

**Rendered by:** `MarketKPIBar` (8 metrics strip) + `RegimeSummary` + `MarketBreadth`.

---

## 1.1 Market KPIBar (NIFTY / BANKNIFTY / VIX / ADV-DEC / REGIME / MONEY FLOW / STRENGTH / SENTIMENT)

### 1. Business Purpose
Condense the entire market state into a single horizontal strip of 8 authoritative
numbers. It is the trader's "vital signs" row — answers *"is it safe and sensible to
be engaged right now?"* before drilling anywhere.

### 2. Owner
**Strategy Engine** (projection assembled by `MarketIntelligenceService`).
The composite Strength/Sentiment fields are owned by **Strategy Engine**
(`CompositeStrengthEngine`). Market levels owned by **Market Data Engine**.

### 3. Data Source
- NIFTY / BANKNIFTY → `MarketStatusService` (Market Data Engine)
- VIX → `MarketState` / `GLOBAL_STATE` (Market Data Engine)
- ADV/DEC → `BreadthEngine` (Strategy Engine)
- REGIME → `MarketRegimeEngine` (Strategy Engine)
- MONEY FLOW → `MoneyFlowEngine` (Strategy Engine)
- STRENGTH → `CompositeStrengthEngine` (Strategy Engine)
- SENTIMENT → `CompositeStrengthEngine` (Strategy Engine)

### 4. Required Data Fields
```
nifty: number|null
banknifty: number|null
vix: number|null
advanceDecline: { advancers, decliners, ratio } | null
marketRegime: string
moneyFlow: number|null
overallStrength: number|null
marketSentiment: string
timestamp: string
dataSource: string
feedStatus: string
errors: string[]
```
Each metric also needs a **tone/color** derived from an explicit rule (see KPIs).

### 5. Refresh Strategy
**Event-driven + poll on mount.** The strip re-reads on `DASHBOARD_REFRESH_EVENT`
and when the page mounts. For live ticks, NIFTY/BANKNIFTY/VIX may stream but the
aggregate strip should refresh on the refresh event. Suggested effective cadence:
**5–15s** during market hours; paused when market closed.

### 6. Loading States
| State | Behavior |
|-------|----------|
| Loading | Each metric shows `...` (ellipsis) placeholder |
| Empty | Shows `--` (em-dash) — meaning "no authoritative value" |
| Error | Whole strip shows banner: `Market data unavailable` |
| Market Closed | Strip remains but values frozen at last close; REGIME/STRENGTH show last computed state |
| Unavailable | `feedStatus`/`dataSource` returned as `none`/`OFFLINE` → render `--` with a muted feed badge |

### 7. User Interactions
- **Hover** on any metric → tooltip with the exact data source/engine and timestamp.
- **Click** a metric → navigate to the corresponding full section (e.g., NIFTY →
  index detail; STRENGTH → Regime/Composite detail).
- **Hover** on REGIME/SENTIMENT → expand supporting evidence summary.

### 8. Backend Dependencies
```
MarketDataEngine (levels, VIX)
        │
        ▼
BreadthEngine ──► ADV/DEC
MarketRegimeEngine ──► REGIME, (sentiment fallback)
MoneyFlowEngine ──► MONEY FLOW
        │
        ▼
CompositeStrengthEngine ──► STRENGTH, SENTIMENT
        │
        ▼
MarketIntelligenceService (assembles strip)
```
The strip's STRENGTH/SENTIMENT must wait for **CompositeStrengthEngine**, which
itself waits for BreadthEngine + MarketRegimeEngine. The strip is only "complete"
once composite is available.

### 9. KPIs
- **ADV/DEC color rule:** ratio ≥ 1 → green, else red. *(Present; formula implicit.)*
- **MONEY FLOW color:** value ≥ 0 → green (`+` prefix), else red. *(Present.)*
- **STRENGTH color:** `overallStrength >= 50` → green, else red. *(Present; threshold assumed.)*
- **SENTIMENT color:** always blue. *(Present, cosmetic.)*
- **Composite Strength formula (SOURCE of truth, do not re-derive):**
  `0.30*trendStrength + 0.25*breadthStrength + 0.20*momentumScore + 0.15*volatilityStrength + 0.10*sentimentScore`.
  *(Formula exists in `CompositeStrengthEngine`.)*
- **VIX effective cadence and its relation to regime:** FLAG — the strip shows VIX
  as a raw number but does not map it to a volatility bucket; the mapping lives in
  the Regime panel. Consider showing a VIX label (Low/Normal/High).

### 10. Future Expansion
Add metrics without layout redesign: the strip is a data-driven list; new KPIs
(e.g., PCR, FII/DII net, turnover) are appended by the projection. Heatmap-free;
no redesign needed.

---

## 1.2 RegimeSummary (Regime / Confidence / Duration / Supporting Evidence)

### 1. Business Purpose
State the **single most important AI conclusion**: the current market regime. It
anchors every downstream decision — which strategies are valid, how much aggression
is warranted, what the expected character of the day is. It answers *"what type of
market is active and how sure is the AI?"*

### 2. Owner
**Strategy Engine** (`MarketRegimeEngine`).

### 3. Data Source
`MarketRegimeEngine` output (projected through `MarketIntelligenceService`).

### 4. Required Data Fields
```
regime: 'Trending'|'Range'|'Volatile'|'Low Volatility'|'Breakout'|'Distribution'|'Accumulation'|'Expansion'|'Compression'
confidence: number
duration: string
supportingEvidence: string[]
trendStrength: number
trendDirection: 'Up'|'Down'|'Neutral'
volatility: number
volatilityRegime: 'Low'|'Normal'|'High'|'Extreme'
momentum: number
momentumRegime: 'Positive'|'Neutral'|'Negative'
regimeHistory: []
timestamp: string
```

### 5. Refresh Strategy
**Event-driven** (on `REGIME_UPDATED_EVENT`). Effective cadence **30–60s** or on
any regime-confidence change. Regime is a slower-moving conclusion; do not poll
faster than the engine recomputes.

### 6. Loading States
| State | Behavior |
|-------|----------|
| Loading | `Loading regime...` |
| Empty | `No regime data` |
| Error | `Regime unavailable` (red) |
| Market Closed | Show last regime + `duration`, mark "stale" |
| Unavailable | Backend returns `regime: "Unknown"`, confidence `0` |

### 7. User Interactions
- **Hover** on a regime → color-coded legend (Trending=green, Range/Compression=amber,
  Volatile/Distribution=red, etc.).
- **Expand** `<Supporting Evidence>` → list of the evidence strings.
- **Drill-down** → regime history / confidence trend.

### 8. Backend Dependencies
```
MarketDataEngine (index/option data)
   │
   ▼
FeatureEngineering (volatility, momentum, structure features)
   │
   ▼
MarketRegimeEngine ──► regime, confidence, duration, evidence
   │
   ▼
CompositeStrengthEngine (consumes regime for trend/momentum/sentiment)
```
The composite STRENGTH/SENTIMENT in the KPI strip depend on this engine finishing.

### 9. KPIs
- **Confidence:** 0–100 from the engine. *(Present as percent.)*
- **Duration:** human-readable regime age (e.g., "3d 4h"). *(Present; format assumed.)*
- **Regime classification:** FLAG — the exact classification thresholds are not
  specified in the page; the engine owns them. The page must render verbatim.
- **Supporting evidence:** FLAG — the evidence strings are generated by the engine;
  the page must never assemble them.

### 10. Future Expansion
The regime enum is data-driven. New regimes, a confidence sparkline, or a regime
history chart can be added as new projections without redesigning the tile.

---

## 1.3 Market Breadth (Advancers / Decliners / A-D Ratio / New Highs / New Lows / Breadth Score / EMA Bands / Gaps / Avg Volume)

### 1. Business Purpose
Quantify **market participation** — how many names are confirming the move. Breadth
is the internal-consistency check on the regime. It answers *"is the index move
healthy (broad) or narrow (a few heavyweights)?"* It decides whether to trust the
trend or expect a reversal.

### 2. Owner
**Strategy Engine** (`BreadthEngine`).

### 3. Data Source
`BreadthEngine` — consumes universe price/volume data (Market Data Engine) and
EMA classifications (Feature Engineering).

### 4. Required Data Fields
```
advancers: number
decliners: number
advanceDeclineRatio: number
newHighs52w: number
newLows52w: number
above20Ema: number
above50Ema: number
above200Ema: number
gapUp: number
gapDown: number
averageVolume: number
breadthScore: number
timestamp: string
```

### 5. Refresh Strategy
**Event-driven** (on `BREADTH_UPDATED_EVENT`). Effective cadence **15–30s** during
market hours.

### 6. Loading States
| State | Behavior |
|-------|----------|
| Loading | `Loading breadth...` |
| Empty | `No breadth data` |
| Error | `Breadth unavailable` (red) |
| Market Closed | Freeze last breadth, mark stale |
| Unavailable | Backend returns zeroed object with `warnings`/`errors`; render zeros |

### 7. User Interactions
- **Hover** on a bar → exact count + percentage of universe.
- **Sort** stat tiles (optional).
- **Drill-down** on New Highs/New Lows → the underlying symbols (link to MarketLeaders).

### 8. Backend Dependencies
```
MarketDataEngine (all universe symbols LTP)
   │
   ▼
FeatureEngineering (EMA state per symbol)
   │
   ▼
BreadthEngine ──► breadth snapshot
```
The ADV/DEC in the KPI strip and the STRENGTH composite depend on this engine.

### 9. KPIs
- **A-D Ratio:** `advancers / decliners`. Color: ≥1 green, else red. *(Present.)*
- **Breadth Score:** 0–100 composite from the engine. Color: ≥50 green, else red. *(Present; formula owned by engine.)*
- **EMA participation bars:** `value / (advancers+decliners) * 100` width. *(Present; relative-to-total.)*
- **Gap Up/Down bars:** same relative width rule. *(Present.)*
- **Avg Volume:** absolute, rendered plain. *(Present.)*
- **FLAG:** Breadth Score formula is not exposed on the page; it must be defined by
  the engine and surfaced for auditability.

### 10. Future Expansion
Add a participation sparkline, a cumulative A-D line, or sector breadth breakdown
as new BreadthEngine projections. No redesign.

---

## 1.4 (Gap) — Trend / Momentum / Sentiment / Liquidity / Market Correlation

**Status:** These are partially present (Momentum & Sentiment appear inside the
Regime panel and Composite; Trend appears as `trendStrength`; Liquidity and
Correlation are **not rendered**).

### Requirements for completeness
| Concept | Required Display | Owner | Status |
|---------|------------------|-------|--------|
| Trend | `trendDirection` + `trendStrength` | Strategy Engine (RegimeEngine) | Partial — in Regime model, not surfaced in UI |
| Momentum | `momentum` + `momentumRegime` | Strategy Engine (RegimeEngine) | Partial — used in composite, not surfaced |
| Sentiment | `marketSentiment` + `sentiment_label` | Strategy Engine (CompositeEngine) | Present (KPI + Commentary) |
| Liquidity | bid/ask spread, depth, turnover | Market Data Engine | **Missing** |
| Correlation | cross-asset / index correlation | Portfolio Engine (`correlation_engine`) | **Missing** |

**Recommendation:** Extend the KPI strip or add a "Market Character" tile surfacing
`trendDirection`, `momentumRegime`, a liquidity gauge, and a correlation index so the
Overview section is complete. These are projections, not new logic.

---

# SECTION 2 — Institutional Positioning

**Purpose of the section.** Reveal what the **smart money** (FII/DII, dealers,
options writers) is doing. It answers *"who is positioned where, and are they adding
or exiting?"* This is a forward-looking counter-party intelligence layer that
complements the price-based Overview.

**Status:** **Not currently rendered** in the live page. The PRD defines the required
widgets and their ownership.

## 2.1 OI Build-up / OI Shift
- **Purpose:** Show net Open Interest change to reveal whether positions are being
  added (build-up) or exited in each strike/contract.
- **Owner:** **Strategy Engine** (Options Flow / OI analytics family) — data from
  Market Data Engine's option chain.
- **Data Source:** Option chain OI deltas (Layer 3 Option Chain) → OI analytics.
- **Required Fields:** `symbol, expiry, strike, oi, oiChange, oiChangePct, direction, category (LongBuildUp|ShortBuildUp|LongUnwinding|ShortCovering), timestamp`.
- **Refresh:** Streaming (option chain ticks) + poll 5–15s.
- **Loading:** loading spinner; **Empty:** "No OI data"; **Error:** "OI unavailable".
- **Interactions:** filter by expiry/strike, sort by `oiChangePct`, drill to strike chart.
- **Dependencies:** `MarketDataEngine → FeatureEngineering (OI features) → OI Analytics`.
- **KPI:** `oiChangePct = (oi_now - oi_prev)/oi_prev*100`. **FLAG:** category logic
  (Long/Short build-up vs unwinding) must be defined by the engine using OI + price correlation.

## 2.2 Dealer Positioning
- **Purpose:** Show net dealer (market-maker) delta/gamma posture to infer the
  market's gravitational pull.
- **Owner:** **Strategy Engine** (Dealer/Options analytics).
- **Data Source:** Option chain greeks aggregated → dealer net exposure.
- **Required Fields:** `dealerNetDelta, dealerNetGamma, dealerPositionCategory (Long|Short|Neutral), confidence, timestamp`.
- **Refresh:** Streaming; 5–15s.

## 2.3 Gamma Exposure / Delta Exposure
- **Purpose:** Quantify the hedging force exerted by dealers. High positive gamma =
  volatility dampening (mean-reverting); negative gamma = volatility amplifying
  (breakout-prone). Answers *"will the market be pinned or explosive?"*
- **Owner:** **Strategy Engine** (Gamma/Delta analytics) — consumes Market Data Engine greeks.
- **Required Fields:** `gammaExposure, gammaExposurePct, deltaExposure, gexZones (GammaWall), trend, timestamp`.
- **Refresh:** Streaming; 5–15s.
- **KPI:** **FLAG** — GEX formula is not on the page; must be defined by the engine
  (sum over strikes of `OI * gamma * 100 * multiplier`, sign-adjusted).

> **Flags:** Institutional/FII-DII positioning, Dealer, Gamma, and Delta are all
> **missing** from the current page. They are required to fully answer the page's
> core question. They must be added as new Strategy Engine projections.

---

# SECTION 3 — Market Internals

**Purpose of the section.** The microstructure and rotation evidence that explains
*why* the AI holds its view. It answers *"is the money actually flowing, where is it
flowing, and who is leading?"*

**Rendered by:** `MarketBreadth` (already in Section 1), `MoneyFlow`, `SectorRotation`,
`RelativeStrength`, `IndustryRanking`, `MarketLeaders`.

---

## 3.1 MoneyFlow (Institutional / Retail / FII / DII / Net Buyers-Sellers / Volume Surge / Capital Rotation / Sector Flow)

### 1. Business Purpose
Show **where capital is moving**. Money flow is the fuel check on the regime — it
confirms whether institutions are backing the move or fading it. Answers *"is the
trend backed by real money?"*

### 2. Owner
**Strategy Engine** (`MoneyFlowEngine`).

### 3. Data Source
`MoneyFlowEngine` — consumes trade/volume flow (Market Data Engine) and sector flows.
FII/DII/institutional/retail/net-buyers/sellers have **no authoritative source** and
are emitted as `null` — never fabricated.

### 4. Required Data Fields
```
institutionalFlow: number|null
retailFlow: number|null
fii: number|null
dii: number|null
netBuyers: number|null
netSellers: number|null
cashFlow: number
derivativesFlow: number
sectorFlow: { sector, flow }[]
indexFlow: number
overallFlow: number
volumeSurge: number
capitalRotation: number
timestamp: string
```

### 5. Refresh Strategy
**Event-driven** (on `MONEY_FLOW_UPDATED_EVENT`). Effective cadence **15–30s**.

### 6. Loading States
Loading → `Loading money flow...`; Empty → `No money flow data`; Error → `Money flow
unavailable`; null fields render `--`; Market Closed → freeze last snapshot.

### 7. User Interactions
- **Hover** on a flow metric → tooltip noting "runtime-limited / no source" when null.
- **Sort/scroll** Sector Flow list (top 8 shown).
- **Filter** sector flow by sector.

### 8. Backend Dependencies
```
MarketDataEngine (trades/volume)
   │
   ▼
FeatureEngineering (flow features)
   │
   ▼
MoneyFlowEngine ──► money flow snapshot
```
The KPI strip's MONEY FLOW metric depends on this engine.

### 9. KPIs
- **Flow color rule:** value ≥ 0 → green, else red; null → muted. *(Present.)*
- **Volume Surge:** shown as `x` multiplier; `>1.5x` green else amber. *(Present; threshold assumed.)*
- **Capital Rotation:** absolute, blue. *(Present.)*
- **FLAG:** `cashFlow`, `derivativesFlow`, `indexFlow`, `overallFlow` are in the
  backend model but **not rendered**; the UI shows `moneyFlow` (overall) in the KPI
  strip. Consider surfacing the cash vs derivatives split.

### 10. Future Expansion
Add flow heatmaps, time-bucketed flow columns, or FII/DII once a source exists —
projection-only additions.

---

## 3.2 SectorRotation (Rank / Sector / Day % / Weekly % / Momentum / Money Flow / Leader / Status)

### 1. Business Purpose
Rank sectors by momentum and money flow to reveal **rotation** — whether leadership
is broadening or narrowing. Answers *"which sectors are the AI favoring and is the
rotation healthy?"* It directly informs sector-level positioning.

### 2. Owner
**Strategy Engine** (`SectorRotationEngine`).

### 3. Data Source
`SectorRotationEngine` — consumes sector index returns (Market Data Engine) and
money flow.

### 4. Required Data Fields
```
rank: number
sector: string
todayReturn: number
weeklyReturn: number
relativeStrength: number
momentum: number
moneyFlow: number
leader: string
status: 'Strong'|'Improving'|'Neutral'|'Weakening'
```

### 5. Refresh Strategy
**Event-driven** (on `SECTOR_ROTATION_UPDATED_EVENT`). Effective cadence **5–15 min**
for rotation (slower-moving than price). Rank is backend-assigned.

### 6. Loading States
Loading → `Loading...`; Empty → `No sectors found`; Error → `Sector rotation unavailable`.

### 7. User Interactions
- **Search** sector names.
- **Sort** by `#`, `Day %`, `Momentum` (ascending/descending toggle).
- **Hover** on status → arrow legend (Strong ↑, Improving ↗, Neutral →, Weakening ↓).
- **Drill-down** → sector constituent leaders.

### 8. Backend Dependencies
```
MarketDataEngine (sector indices)
   │
   ▼
FeatureEngineering (momentum)
   │
   ▼
SectorRotationEngine ──► ranked sectors
```

### 9. KPIs
- **Day % color:** ≥0 green (`+`), else red. *(Present.)*
- **Momentum color:** ≥0 green, else red. *(Present.)*
- **Status mapping:** Strong=green, Improving=blue, Neutral=amber, Weakening=red. *(Present.)*
- **FLAG:** `relativeStrength`, `moneyFlow`, `leader` are in the model but **not
  rendered** in the current table columns. The full column set is required for
  rotation analysis.

### 10. Future Expansion
Add a rotation timeline/sparkline per sector, or a leader column — data-driven.

---

## 3.3 RelativeStrength (Rank / Industry / Strength / Momentum / Score)

### 1. Business Purpose
Rank industries by relative strength vs the broad market to identify **outperformers
and laggards**. Answers *"which industries have structural tailwinds?"* It is the
sector-allocation decision input.

### 2. Owner
**Strategy Engine** (`RelativeStrengthEngine`).

### 3. Data Source
`RelativeStrengthEngine` — consumes industry index returns vs benchmark.

### 4. Required Data Fields
```
rank: number
industry: string
strength: number
momentum: number
volume: number
trend: 'Up'|'Down'|'Sideways'
leadership: number
score: number
```

### 5. Refresh Strategy
**Event-driven** (on `RELATIVE_STRENGTH_UPDATED_EVENT`). Effective cadence **5–15 min**.

### 6. Loading States
Loading → `Loading...`; Empty → `No data`; Error → `Relative strength unavailable`.

### 7. User Interactions
- **Search** industries.
- **Sort** by `#`, `Strength`, `Momentum`, `Score` (default desc, best first).
- **Drill-down** → industry constituents.

### 8. Backend Dependencies
```
MarketDataEngine (industry indices)
   │
   ▼
FeatureEngineering (momentum)
   │
   ▼
RelativeStrengthEngine ──► ranked industries
```

### 9. KPIs
- **Strength color:** ≥50 green, else red. *(Present; threshold assumed.)*
- **Momentum color:** ≥0 green, else red. *(Present.)*
- **Score color:** ≥70 green, 40–69 amber, <40 red. *(Present.)*
- **Score formula:** FLAG — composite of strength/momentum/volume/leadership; must
  be defined by the engine.

### 10. Future Expansion
Add RS ratio charts, rank-change deltas, or trend icons — projection additions.

---

## 3.4 IndustryRanking (Industry / Mkt Cap / Day / Wk / Mo % / RS / Momentum / Breadth / Flow / Trend / Rating)

### 1. Business Purpose
A comprehensive, sortable industry scorecard with a letter **rating** (A–E) that
distills an industry's attractiveness. Answers *"which industries should we focus on
and which should we avoid?"*

### 2. Owner
**Strategy Engine** (`IndustryRankingEngine`).

### 3. Data Source
`IndustryRankingEngine` — aggregates returns, RS, breadth, and money flow per industry.

### 4. Required Data Fields
```
industry: string
marketCap: number
dailyPercent: number
weeklyPercent: number
monthlyPercent: number
rs: number
momentum: number
breadth: number
moneyFlow: number
trend: 'Up'|'Down'|'Sideways'
rating: 'A'|'B'|'C'|'D'|'E'
```

### 5. Refresh Strategy
**Event-driven** (on `INDUSTRY_RANKING_UPDATED_EVENT`). Effective cadence **5–15 min**.

### 6. Loading States
Loading → `Loading...`; Empty → `No data`; Error → `Industry ranking unavailable`.

### 7. User Interactions
- **Search** industries.
- **Sort** by any numeric column (resets to page 0).
- **Pagination** (25/page, prev/next).
- **Drill-down** → industry constituents.

### 8. Backend Dependencies
```
MarketDataEngine (industry universe)
   │
   ▼
FeatureEngineering (momentum, breadth)
   │
   ▼
IndustryRankingEngine ──► ranked industries + ratings
```

### 9. KPIs
- **Mkt Cap** rendered as `X.X Cr` (Cap/1e7). *(Present; formatting.)*
- **Day/Wk/Mo % color:** ≥0 green, else red. *(Present.)*
- **RS color:** ≥50 green, else red. *(Present; threshold assumed.)*
- **Breadth color:** ≥0.5 green, else red. *(Present; threshold assumed.)*
- **Rating mapping:** A=green, B=blue, C=amber, D=red, E=red. *(Present.)*
- **FLAG:** Rating (A–E) formula is not exposed; must be defined by the engine from
  the composite of RS/momentum/breadth/flow/trend.

### 10. Future Expansion
Add industry sparklines, a watchlist toggle, or composite rating history — data-driven.

---

## 3.5 MarketHeatmap (Symbol / Sector / Market Cap / Daily Change / Volume / Color)

### 1. Business Purpose
A treemap-style visual of the entire universe at a glance, color-coded by daily
change. Answers *"is the market broadly green or red, and where is the concentration?"*

### 2. Owner
**Strategy Engine** (`HeatmapEngine`).

### 3. Data Source
`HeatmapEngine` — produces **backend-supplied rendering values** (color, weight,
strength, intensity). The page renders them verbatim and **never computes colors**.

### 4. Required Data Fields
```
symbol: string
sector: string
marketCap: number
dailyChange: number
volume: number
color: string   (backend-supplied)
weight: number  (backend-supplied, optional)
strength: number (backend-supplied, optional)
intensity: number (backend-supplied, optional)
```

### 5. Refresh Strategy
**Event-driven** (on `HEATMAP_UPDATED_EVENT`). Effective cadence **15–30s**.

### 6. Loading States
Loading → `Loading heatmap...`; Empty → `No heatmap data`; Error → `Heatmap unavailable`.

### 7. User Interactions
- **Filter** by sector (dropdown).
- **Hover** cell → tooltip: `Symbol (Sector): +X.XX% | Vol: N`.
- **Click** cell → drill into symbol detail.

### 8. Backend Dependencies
```
MarketDataEngine (all symbols)
   │
   ▼
FeatureEngineering
   │
   ▼
HeatmapEngine ──► cells with colors
```

### 9. KPIs
- **Color:** fully backend-supplied; page must not interpret. *(Present — enforced.)*
- **Daily Change** shown with `+/-` and sign-appropriate magnitude. *(Present.)*
- **FLAG:** the color scale (green/red thresholds, intensity) is owned by
  `HeatmapEngine` and must be documented alongside the engine.

### 10. Future Expansion
Add size-by-market-cap weighting (already a field), sector grouping, or a
sector-toggle — data-driven.

---

## 3.6 MarketLeaders (New Highs / New Lows / Breakouts / Breakdowns)

### 1. Business Purpose
Surface the **symbols making new 52-week highs/lows and strong breakouts/weak
breakdowns**. These are the concrete expressions of the breadth/rotation view.
Answers *"which specific names is the market rewarding or punishing?"*

### 2. Owner
**Strategy Engine** (`MarketLeadersEngine`).

### 3. Data Source
`MarketLeadersEngine` — scans universe for 52-week extremes and breakout/breakdown
patterns.

### 4. Required Data Fields
```
highs52w: { symbol, price, volume }[]
lows52w: { symbol, price, volume }[]
intradayHighs: { symbol, price, change }[]
intradayLows: { symbol, price, change }[]
strongBreakouts: { symbol, price, volume }[]
weakBreakdowns: { symbol, price, volume }[]
timestamp: string
```

### 5. Refresh Strategy
**Event-driven** (on `MARKET_LEADERS_UPDATED_EVENT`). Effective cadence **1–5 min**.

### 6. Loading States
Loading → `Loading...`; Empty tabs → `No 52-week highs` / `No 52-week lows` /
`No breakouts` / `No breakdowns`; Error → `Leaders unavailable`.

### 7. User Interactions
- **Tabs:** New Highs / New Lows / Breakouts (Breakouts shows Strong + Weak).
- **Hover** on a row → price/volume detail.
- **Drill-down** → symbol detail.

### 8. Backend Dependencies
```
MarketDataEngine (universe)
   │
   ▼
FeatureEngineering (pattern/breakout features)
   │
   ▼
MarketLeadersEngine ──► categorized leaders
```

### 9. KPIs
- **Price** shown to 1 decimal. *(Present.)*
- **Volume** shown as `X.XL` (lakhs). *(Present; formatting.)*
- **Breakout vs Breakdown classification:** FLAG — threshold logic owned by the
  engine (price vs resistance + volume confirmation).

### 10. Future Expansion
Add time-window filters (today/this week), a sector column, or percentile rank —
projection additions.

---

## 3.7 (Present in page) — PCR Evolution, Volume Profile, VWAP Position, Advance-Decline line

**Status:** Advance-Decline is present as a snapshot (A-D ratio). The following are
**not rendered** and are required to complete Market Internals:

| Concept | Required Display | Owner | Status |
|---------|------------------|-------|--------|
| PCR Evolution | PCR line over time | Strategy Engine | **Missing** |
| Volume Profile | price-by-volume histogram | Market Data / Feature Engineering | **Missing** |
| VWAP Position | index/symbol price vs session VWAP | Market Data Engine | **Missing** |
| Advance-Decline line | cumulative A-D breadth line | Strategy Engine (BreadthEngine) | **Missing** |
| Weakest / Strongest Sector | explicit labels | Strategy Engine (SectorRotationEngine) | **Missing** (derivable from rank) |

**Recommendation:** Add a "Breadth & Microstructure" full-width tile with PCR
evolution, cumulative A-D line, VWAP position gauge, and a smallest/largest sector
callout. These are projections of existing/new Strategy Engine outputs.

---

# SECTION 4 — Options Intelligence

**Purpose of the section.** Reveal the **options market's consensus** — the strikes
where dealers are concentrated and the market's expected range. Answers *"where is
the market most likely to be pinned, and how far is it expected to move?"*

**Status:** **Not rendered** in the live page. Required widgets:

## 4.1 Max Pain
- **Purpose:** Strike with the greatest total option value (calls+puts OI). The
  level where the market is magnetically drawn by dealer hedging.
- **Owner:** **Strategy Engine** (Options analytics).
- **Data Source:** Option chain OI (Market Data Engine).
- **Fields:** `maxPainStrike, expiry, totalOiAtStrike, distanceFromSpot, direction`.
- **Refresh:** 5–15s poll / streaming.
- **KPI:** max pain = strike maximizing `Σ(call OI·|spot−K|) + Σ(put OI·|spot−K|)`. **FLAG:** formula ownership.

## 4.2 Gamma Wall
- **Purpose:** Strike with the highest gamma concentration (dealer hedging anchor).
- **Owner:** **Strategy Engine.**
- **Fields:** `gammaWallStrike, gexValue, gexSign, distanceFromSpot`.
- **Refresh:** streaming 5–15s.

## 4.3 OI Concentration
- **Purpose:** Show where OI is concentrated across strikes (PE/CE).
- **Owner:** **Strategy Engine.**
- **Fields:** `strike, expiry, callOi, putOi, callOichange, putOiChange, concentrationPct`.
- **Refresh:** 5–15s.

## 4.4 Expected Move
- **Purpose:** The ATM-strangle-based expected daily range.
- **Owner:** **Probability Engine** (or Market Data Engine vol).
- **Fields:** `expectedMove, upperRange, lowerRange, atmIV, expiry`.
- **Refresh:** 5–15s.
- **KPI:** Expected Move ≈ `spot × IV(%) × √(days/365)`. **FLAG.**

## 4.5 Volatility Smile / Skew
- **Purpose:** Show IV across strikes to reveal fear (put skew) or complacency.
- **Owner:** **Strategy Engine / Market Data Engine** (vol surface).
- **Fields:** `strike, expiry, iv, callIv, putIv, skewValue, smileShape`.
- **Refresh:** 5–15s.

## 4.6 IV Rank / IV Percentile
- **Purpose:** Where current IV sits vs its 52-week range/percentile.
- **Owner:** **Market Data Engine** (vol analytics).
- **Fields:** `ivRank, ivPercentile, currentIv, highIv52w, lowIv52w`.
- **Refresh:** 1–5 min.
- **KPI:** `IV%ile = (currentIV − low52w)/(high52w − low52w) × 100`. **FLAG.**

## 4.7 Dealer Risk
- **Purpose:** Aggregate dealer gamma/delta risk posture (risk-on/off).
- **Owner:** **Strategy Engine.**
- **Fields:** `dealerNetGamma, dealerNetDelta, dealerRiskCategory, gexZones`.
- **Refresh:** 5–15s.

> **Flags:** All of Section 4 is **missing**. Options Intelligence is central to the
> page's core question ("how does the AI understand the market") and must be added
> as Strategy Engine projections over the option chain.

---

# SECTION 5 — AI Market Context

**Purpose of the section.** This is the **synthesis layer** — where the AI converts
all the raw evidence (breadth, regime, money flow, options, internals) into a single
coherent narrative and stance. It directly answers *"how does the AI understand the
market and why?"*

**Rendered by:** `RegimeSummary` (regime + evidence), `MarketCommentary` (narrative),
and the composite strength/sentiment surfaced in the KPI strip.

## 5.1 How the AI assembles Market Context
The AI does **not** invent a narrative. It runs a deterministic synthesis chain:

```
Breadth + Regime + VIX
        │
        ▼
CompositeStrengthEngine
   ├─► overall_market_strength (0-100)
   ├─► trend_strength, momentum_score, breadth_strength,
   │    volatility_strength, market_sentiment_score
   ├─► strength_label (Strong/Moderate/Neutral/Weak/Very Weak)
   └─► sentiment_label (Bullish/Mildly Bullish/Neutral/...)
        │
        ▼
MarketCommentaryEngine ──► regime narrative + sector highlights
        │                    + money-flow note + breadth note + outlook
        ▼
Market Context (regime, confidence, bias, brain score, trade environment)
```

## 5.2 Deliverables (per the section)

| Concept | Definition | Owner | Rendered by |
|---------|-----------|-------|-------------|
| **Market Context** | The unified narrative sentence + regime label | Strategy Engine (CommentaryEngine) | RegimeSummary + MarketCommentary |
| **Regime** | The classified regime with confidence | Strategy Engine (RegimeEngine) | RegimeSummary |
| **Confidence** | 0–100 agreement level of the regime | Strategy Engine (RegimeEngine) | RegimeSummary |
| **Market Bias** | `sentiment_label` (Bullish/Bearish/Neutral) | Strategy Engine (CompositeEngine) | KPI SENTIMENT |
| **Brain Score** | A market-level composite score (analogous to the symbol-level brain score) | Brain AI / Strategy Engine | Not currently rendered — **flag** |
| **Trade Environment** | A derived "favorable/neutral/unfavorable" stance combining strength + volatility + correlation | Strategy Engine / Risk Engine | Not currently rendered — **flag** |

## 5.3 MarketCommentary (Regime / Summary / Sector Highlights / Money Flow / Breadth / Outlook)

### 1. Business Purpose
Produce the **human-readable "why"** behind the AI's understanding. It is the
conclusion of the synthesis chain — the narrative that ties every engine together.
Answers *"can the AI explain its market view in one paragraph?"*

### 2. Owner
**Strategy Engine** (`MarketCommentaryEngine`). The page is a renderer only and
**never generates text**.

### 3. Data Source
`MarketCommentaryEngine` — synthesizes regime, breadth, money flow, sector rotation.

### 4. Required Data Fields
```
regime: string
summary: string
sectorHighlights: { sector, note }[]
moneyFlowNote: string
breadthNote: string
outlook: string
timestamp: string
```

### 5. Refresh Strategy
**Event-driven** (on `MARKET_COMMENTARY_UPDATED_EVENT`) — generated after the
underlying engines update. Effective cadence **1–5 min** (narrative need not update
on every tick).

### 6. Loading States
Loading (`&& !commentary`) → `Loading commentary...`; Empty → `No commentary data`;
Error → `Commentary unavailable`.

### 7. User Interactions
- **Hover/expand** each note block (Sector Highlights, Money Flow, Breadth, Outlook).
- **Copy** the narrative (optional).
- **Drill** a sector highlight → sector rotation view.

### 8. Backend Dependencies
```
BreadthEngine ─┐
MarketRegimeEngine ─┼─► CompositeStrengthEngine ─┐
MoneyFlowEngine ─┘                                ├─► MarketCommentaryEngine
SectorRotationEngine ────────────────────────────┘
```
Commentary is the **last** thing to update — it waits for all inputs.

### 9. KPIs
- **Regime label** (green). *(Present.)*
- **Sector Highlights** (amber header). *(Present.)*
- **Money Flow note** (blue). *(Present.)*
- **Breadth note** (green). *(Present.)*
- **Outlook** (purple). *(Present.)*
- **FLAG:** The narrative text is fully engine-generated; the page defines no
  metric. The engine must be auditable (each sentence traceable to an evidence field).

### 10. Future Expansion
Add an evidence→narrative trace view, a "confidence of narrative," or a
regime-change alert — projection additions.

---

# SECTION 6 — Evidence

**Purpose of the section.** Every AI conclusion must be **explainable**. This section
shows the supporting and conflicting evidence behind each stance. Answers *"why did
the AI conclude this, and what would change its mind?"*

**Status:** Partially rendered — `RegimeSummary` shows `supportingEvidence[]` and
`MarketCommentary` shows narratives. The full evidence model (features, indicators,
strategies, signals, conflicts) is **not** exposed.

## 6.1 Evidence Model (required per conclusion)

For each AI conclusion (regime, bias, strength), the page must be able to render:

| Evidence Type | Definition | Owner | Status |
|---------------|-----------|-------|--------|
| **Supporting Features** | The engineered features that drove the conclusion (e.g., `momentum_score`, `breadth_strength`) | Feature Engineering | Missing — expose from feature store |
| **Supporting Indicators** | The raw indicators (EMA state, AD ratio, VIX level) | Market Data / Feature Engineering | Partial (breadth bars) |
| **Supporting Strategies** | Which strategy family the regime favors | Strategy Engine | Missing |
| **Supporting Signals** | The concrete signals (breakouts, OI build-up) | Scanner / Signal layer | Missing |
| **Conflicting Evidence** | Features/indicators that argue against the conclusion | Strategy Engine | Missing — **critical** for trust |

## 6.2 RegimeSummary Supporting Evidence (rendered)
- **Purpose:** List the concrete evidence strings the regime engine used.
- **Owner:** **Strategy Engine** (`MarketRegimeEngine`).
- **Fields:** `supportingEvidence: string[]`.
- **Interactions:** expandable list; each item should be traceable.
- **FLAG:** The page shows *supporting* evidence only. Add a **Conflicting Evidence**
  block so the AI discloses what would invalidate its view.

## 6.3 Recommendation
Render an **"Evidence" drawer** per conclusion with five labeled lists
(Supporting Features / Indicators / Strategies / Signals / Conflicting). This is a
projection of existing engine internals — no new calculation.

---

# SECTION 7 — Risk Environment

**Purpose of the section.** Translate the AI's market understanding into an
**operational risk posture**. Answers *"is it safe to deploy capital, and what are
the tail risks?"* This is the bridge between Market Intelligence and the Risk /
Capital engines.

**Status:** **Not rendered.** Required widgets:

| Concept | Required Display | Owner |
|---------|------------------|-------|
| **Risk On / Risk Off** | A binary/tri-state posture gauge (Risk-On / Neutral / Risk-Off) | Risk Engine |
| **Liquidity** | Tradable liquidity / spread percentile across universe | Market Data / Risk Engine |
| **Volatility** | Current vol regime + expected move | Market Data / Risk Engine |
| **Correlation** | Cross-asset/within-portfolio correlation index | Portfolio Engine (`correlation_engine`) |
| **Gap Risk** | Overnight gap probability / expected gap | Risk Engine |
| **Event Risk** | Upcoming macro/earnings/expiry events impact | Monitoring / Risk Engine |

### Recommended "Risk Environment" tile
- **Purpose:** A single posture summary that the Capital Allocation and Execution
  engines present to the trader.
- **Owner:** **Risk Engine** (aggregation), consuming Market Data, Portfolio, and
  Strategy engine outputs.
- **Fields:**
  ```
  riskOnOff: 'RISK_ON'|'NEUTRAL'|'RISK_OFF'
  liquidityScore: number
  volatilityRegime: string
  correlationIndex: number
  gapRisk: number
  eventRisk: number
  riskBudgetSuggested: number
  timestamp: string
  ```
- **Refresh:** Event-driven; 30–60s.
- **Loading states:** standard loading/empty/error/market-closed.
- **KPI flags:** The Risk-On/Off score and gap/event risk formulas are **not
  defined** on the page; they must be owned and documented by the Risk Engine.

---

# SECTION 8 — Timeline

**Purpose of the section.** Show how the **market narrative evolves through the
trading day** — regime changes, breadth shifts, money-flow inflections, and key
events. Answers *"how did the AI's understanding change, and what caused it?"*

**Status:** **Not rendered.** Required widget:

## 8.1 Market Narrative Timeline
- **Purpose:** A chronological, event-driven log of AI conclusion changes. The
  trader reviews it to understand *why* the AI's stance shifted at a point in time.
- **Owner:** **Strategy Engine** (via `MarketIntelligenceService` event log) +
  **Monitoring Engine** for event timestamps.
- **Data Source:** The same event bus the projection subscribes to
  (`BREADTH_UPDATED_EVENT`, `REGIME_UPDATED_EVENT`, `MARKET_COMPOSITE_UPDATED_EVENT`,
  `SECTOR_ROTATION_UPDATED_EVENT`, `MONEY_FLOW_UPDATED_EVENT`, etc.).
- **Required Fields:**
  ```
  timeline: { time, type, description, before, after, confidenceBefore, confidenceAfter }[]
  totalCount: number
  updatedAt: string
  ```
- **Refresh:** Event-driven (append on each engine update). Effective cadence: on event.
- **Loading states:** Loading → `Loading timeline...`; Empty → `No events yet`;
  Error → `Timeline unavailable`.
- **Interactions:**
  - **Filter** by event type (Regime / Breadth / Money Flow / Sector / Composite).
  - **Expand** an event → show `before`/`after` values and the evidence that triggered it.
  - **Drill-down** → jump to the affected widget.
- **Backend Dependencies:** The timeline is the **most downstream** — it records
  every engine event. It must be populated by the event bus, not by polling.
- **KPI:** No calculated metric; it is a log. **FLAG:** the `before`/`after` delta
  rendering is a new projection over the event bus.
- **Future Expansion:** Add regime-change severity, a "why now" annotation, and
  replay — data-driven.

---

# 9. Cross-Section Data Flow & Refresh Summary

```
MarketDataEngine (levels, VIX, option chain, sector/industry indices)
        │
        ▼
FeatureEngineering (momentum, EMA, breadth, flow, greeks, vol features)
        │
        ▼
┌───────────────┬──────────────────┬───────────────────┬────────────────────┐
│ BreadthEngine │ MarketRegimeEngine│ SectorRotationEng │ MoneyFlowEngine    │
│ (1.3, 3.1)    │ (1.2, 5.2)       │ (3.2)             │ (3.1)              │
└───────┬───────┴────────┬─────────┴─────────┬─────────┴──────────┬─────────┘
        │                │                   │                   │
        ▼                ▼                   ▼                   ▼
        └────────────► CompositeStrengthEngine ◄───────────────┘
                      (1.1 STRENGTH/SENTIMENT, 5.2)
                              │
                              ▼
                MarketCommentaryEngine (5.3 narrative)
                              │
                              ▼
                MarketIntelligenceService (projection read-model)
                              │
                              ▼
                Market Intelligence Page (renders only)
```

### Refresh strategy by widget
| Widget | Strategy | Effective interval |
|--------|----------|--------------------|
| MarketKPIBar | Event-driven + poll-on-mount | 5–15s |
| RegimeSummary | Event-driven | 30–60s |
| MarketBreadth | Event-driven | 15–30s |
| SectorRotation | Event-driven | 5–15 min |
| MoneyFlow | Event-driven | 15–30s |
| RelativeStrength | Event-driven | 5–15 min |
| IndustryRanking | Event-driven | 5–15 min |
| MarketHeatmap | Event-driven | 15–30s |
| MarketLeaders | Event-driven | 1–5 min |
| MarketCommentary | Event-driven | 1–5 min |
| (New) Options Intelligence | Streaming + poll | 5–15s |
| (New) Risk Environment | Event-driven | 30–60s |
| (New) Timeline | Event-driven (append) | On event |

---

# 10. Missing-Formula & Assumption Register

| # | Metric | Status | Required Owner |
|---|--------|--------|----------------|
| 1 | Breadth Score (0–100) | Formula not exposed | Strategy Engine |
| 2 | Regime classification thresholds | Not exposed | Strategy Engine |
| 3 | Relative Strength Score | Formula not exposed | Strategy Engine |
| 4 | Industry Rating (A–E) | Formula not exposed | Strategy Engine |
| 5 | Sector Rotation status (Strong→Weakening) | Thresholds not exposed | Strategy Engine |
| 6 | Money Flow cash vs derivatives split | Not rendered | Strategy Engine |
| 7 | STRENGTH color threshold (≥50) | Assumed | Strategy Engine |
| 8 | Volume Surge threshold (1.5x) | Assumed | Strategy Engine |
| 9 | RS threshold (50), Breadth threshold (0.5) | Assumed | Strategy Engine |
| 10 | Max Pain / Gamma Wall / Expected Move / IV%ile | Missing entirely | Strategy / Market Data / Probability |
| 11 | Dealer / Gamma / Delta exposure | Missing entirely | Strategy Engine |
| 12 | OI build-up / unwinding categories | Missing entirely | Strategy Engine |
| 13 | Risk-On/Off, Gap Risk, Event Risk | Missing entirely | Risk Engine |
| 14 | Timeline before/after deltas | Missing entirely | Strategy + Monitoring |
| 15 | Market Brain Score / Trade Environment | Missing entirely | Brain AI / Strategy / Risk |
| 16 | Liquidity & Correlation gauges | Missing entirely | Market Data / Portfolio |

---

# 11. Final Definition

The **Market Intelligence page** is the AI's **read-model of market cognition**. It
must answer *"How does the AI currently understand the market, and why?"* by:

1. **Stating the market state** (levels, regime, volatility, strength, sentiment) —
   Section 1.
2. **Revealing institutional/OI/dealer positioning** — Section 2 (to be added).
3. **Showing market internals and rotation** (breadth, money flow, sector/industry
   strength, leaders) — Section 3.
4. **Surfacing options consensus** (max pain, gamma wall, expected move, IV) —
   Section 4 (to be added).
5. **Synthesizing a coherent AI context and narrative** — Section 5.
6. **Proving every conclusion with evidence** (supporting + conflicting) —
   Section 6.
7. **Translating understanding into a risk posture** — Section 7 (to be added).
8. **Tracking how the narrative evolves through the day** — Section 8 (to be added).

Every widget is a **single-owner projection** of an authoritative engine. The page
never calculates, ranks, or narrates — it renders the AI's conclusions and the
evidence behind them, and it clearly flags whenever an engine has not yet produced
an answer rather than fabricating one.
