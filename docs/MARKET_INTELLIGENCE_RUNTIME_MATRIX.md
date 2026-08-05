# Market Intelligence — Runtime Ownership Matrix

## Evidence-Based Analysis

### Legend
- ✅ **EXISTS** — Backend engine/runtime produces this field
- ⚠️ **PARTIAL** — Some sub-fields exist, but not the full contract
- ❌ **MISSING** — No backend engine or runtime producer exists
- 🔄 **DERIVED** — Value is derived from other data (not a first-class computation)

---

## Workstream 1: Market Summary KPI Bar

| Field | Owner Exists? | Evidence Source | Owner |
|-------|--------------|-----------------|-------|
| `nifty` | ✅ | `market_status_service.get_market_status()` → `status.get("nifty")` | `market_status_service` (Layer 1) |
| `banknifty` | ✅ | `market_status_service.get_market_status()` → `status.get("banknifty")` | `market_status_service` (Layer 1) |
| `vix` | ✅ | `market_state.py` GLOBAL_STATE `{"vix": 15.0}` + INDIA VIX token 264969 in live feed | `market_state` / `market_feed` (Layer 1) |
| `advanceDecline.advancers` | ❌ | No breadth engine computes advancers/decliners | **MISSING** |
| `advanceDecline.decliners` | ❌ | No breadth engine computes advancers/decliners | **MISSING** |
| `advanceDecline.ratio` | ❌ | No breadth engine computes A/D ratio | **MISSING** |
| `marketRegime` | ⚠️ | Regime exists as `expiry_state` ("STABLE") in option chain analytics, but no full MarketRegimeEngine | `analytics_service` (partial) |
| `moneyFlow` | ❌ | No MoneyFlowEngine exists. No FII/DII/institutional flow computation | **MISSING** |
| `overallStrength` | ❌ | No composite strength metric computed | **MISSING** |
| `marketSentiment` | ⚠️ | Sentiment derived from PCR in `analytics_service` (neutral/bullish/bearish) | `analytics_service` (partial) |

**Summary: 3/9 fields have full backend ownership. 2 partial. 4 missing.**

---

## Workstream 2: Market Breadth

| Field | Owner Exists? | Evidence | Owner |
|-------|--------------|----------|-------|
| `advancers` | ❌ | No breadth engine. `feature_engine.py` has `market_breadth` but it's a 0.0/0.5/1.0 signal score, not advancers count | **MISSING** |
| `decliners` | ❌ | Same as above | **MISSING** |
| `advanceDeclineRatio` | ❌ | Not computed | **MISSING** |
| `newHighs52w` | ❌ | No 52-week high/low computation | **MISSING** |
| `newLows52w` | ❌ | No 52-week high/low computation | **MISSING** |
| `above20Ema` | ❌ | No EMA cross computation across universe | **MISSING** |
| `above50Ema` | ❌ | No EMA cross computation across universe | **MISSING** |
| `above200Ema` | ❌ | No EMA cross computation across universe | **MISSING** |
| `gapUp` | ❌ | No gap detection engine | **MISSING** |
| `gapDown` | ❌ | No gap detection engine | **MISSING** |
| `breadthScore` | ❌ | No composite breadth score | **MISSING** |
| `averageVolume` | ❌ | No average volume computation | **MISSING** |

**Summary: 0/12 fields have backend ownership. All missing.**

---

## Workstream 3: Market Regime

| Field | Owner Exists? | Evidence | Owner |
|-------|--------------|----------|-------|
| `regime` | ⚠️ | Regime labels exist as `expiry_state` ("STABLE"/"NORMAL") in analytics_service, and as inferred labels in feature_engine/probability_engine. But no dedicated MarketRegimeEngine produces a canonical regime with confidence/evidence | `analytics_service` (partial — only "STABLE" from expiry_state) |
| `confidence` | ❌ | No regime confidence score computed | **MISSING** |
| `duration` | ❌ | No regime duration tracking | **MISSING** |
| `supportingEvidence` | ❌ | No evidence accumulated for regime classification | **MISSING** |
| `trendStrength` | ❌ | No trend strength metric (ADX, etc.) | **MISSING** |
| `volatility` | ❌ | No volatility regime metric (HV, IV percentile) | **MISSING** |
| `momentum` | ❌ | No momentum metric (RSI, ROC) owned by regime engine | **MISSING** |

**Summary: 0/7 fields have full backend ownership. 1 partial. 6 missing.**

---

## Workstream 4: Sector Rotation

| Field | Owner Exists? | Evidence | Owner |
|-------|--------------|----------|-------|
| `rank` | ❌ | No sector ranking engine | **MISSING** |
| `sector` | ❌ | No sector classification data loaded | **MISSING** |
| `todayReturn` | ❌ | No sector return computation | **MISSING** |
| `weeklyReturn` | ❌ | No sector weekly return | **MISSING** |
| `relativeStrength` | ❌ | No sector RS computation | **MISSING** |
| `momentum` | ❌ | No sector momentum | **MISSING** |
| `moneyFlow` | ❌ | No sector-level money flow | **MISSING** |
| `leader` | ❌ | No sector leader identification | **MISSING** |
| `status` | ❌ | No rotation status (Strong/Improving/Neutral/Weakening) | **MISSING** |

**Summary: 0/9 fields have backend ownership. All missing.**

---

## Workstream 5: Money Flow

| Field | Owner Exists? | Evidence | Owner |
|-------|--------------|----------|-------|
| `institutionalFlow` | ❌ | No institutional flow computation | **MISSING** |
| `retailFlow` | ❌ | No retail flow computation | **MISSING** |
| `sectorFlow` | ❌ | No sector-level flow aggregation | **MISSING** |
| `fii` | ❌ | No FII data ingestion | **MISSING** |
| `dii` | ❌ | No DII data ingestion | **MISSING** |
| `netBuyers` | ❌ | No net buyers computation | **MISSING** |
| `netSellers` | ❌ | No net sellers computation | **MISSING** |
| `volumeSurge` | ❌ | No volume surge detection | **MISSING** |
| `capitalRotation` | ❌ | No capital rotation metric | **MISSING** |

**Summary: 0/9 fields have backend ownership. All missing.**

---

## Workstream 6: Relative Strength

| Field | Owner Exists? | Evidence | Owner |
|-------|--------------|----------|-------|
| `rank` | ❌ | No industry ranking engine | **MISSING** |
| `industry` | ❌ | No industry classification | **MISSING** |
| `strength` | ❌ | No industry strength metric | **MISSING** |
| `momentum` | ❌ | No industry momentum | **MISSING** |
| `volume` | ❌ | No industry volume aggregation | **MISSING** |
| `trend` | ❌ | No industry trend classification | **MISSING** |
| `leadership` | ❌ | No leadership score | **MISSING** |
| `score` | ❌ | No composite score | **MISSING** |

**Summary: 0/8 fields have backend ownership. All missing.**

---

## Workstream 7: Industry Ranking

| Field | Owner Exists? | Evidence | Owner |
|-------|--------------|----------|-------|
| `industry` | ❌ | No industry classification | **MISSING** |
| `marketCap` | ❌ | No market cap aggregation | **MISSING** |
| `dailyPercent` | ❌ | No daily return aggregation | **MISSING** |
| `weeklyPercent` | ❌ | No weekly return | **MISSING** |
| `monthlyPercent` | ❌ | No monthly return | **MISSING** |
| `rs` | ❌ | No relative strength | **MISSING** |
| `momentum` | ❌ | No momentum | **MISSING** |
| `breadth` | ❌ | No industry breadth | **MISSING** |
| `moneyFlow` | ❌ | No industry flow | **MISSING** |
| `trend` | ❌ | No trend classification | **MISSING** |
| `rating` | ❌ | No rating (A/B/C/D/E) | **MISSING** |

**Summary: 0/11 fields have backend ownership. All missing.**

---

## Workstream 8: Market Heatmap

| Field | Owner Exists? | Evidence | Owner |
|-------|--------------|----------|-------|
| `symbol` | ❌ | No heatmap symbol aggregation | **MISSING** |
| `sector` | ❌ | No sector mapping | **MISSING** |
| `marketCap` | ❌ | No market cap data | **MISSING** |
| `dailyChange` | ❌ | No daily change per symbol aggregated | **MISSING** |
| `volume` | ❌ | No volume per symbol | **MISSING** |
| `color` | ❌ | No color computation | **MISSING** |

**Summary: 0/6 fields have backend ownership. All missing.**

---

## Workstream 9: Market Leaders

| Field | Owner Exists? | Evidence | Owner |
|-------|--------------|----------|-------|
| `highs52w` | ❌ | No 52-week high tracker | **MISSING** |
| `lows52w` | ❌ | No 52-week low tracker | **MISSING** |
| `intradayHighs` | ❌ | No intraday high tracker | **MISSING** |
| `intradayLows` | ❌ | No intraday low tracker | **MISSING** |
| `strongBreakouts` | ❌ | No breakout detector | **MISSING** |
| `weakBreakdowns` | ❌ | No breakdown detector | **MISSING** |

**Summary: 0/6 fields have backend ownership. All missing.**

---

## Workstream 10: Market Commentary

| Field | Owner Exists? | Evidence | Owner |
|-------|--------------|----------|-------|
| `regime` | ⚠️ | Regime label available from analytics_service expiry_state | `analytics_service` (partial) |
| `summary` | ❌ | No AI summary generation for market-wide state | **MISSING** |
| `sectorHighlights` | ❌ | No sector highlights generation | **MISSING** |
| `moneyFlowNote` | ❌ | No money flow commentary | **MISSING** |
| `breadthNote` | ❌ | No breadth commentary | **MISSING** |
| `outlook` | ❌ | No market outlook generation | **MISSING** |

**Summary: 0/6 fields have full backend ownership. 1 partial. 5 missing.**

---

## Overall Summary

| Category | Total Fields | ✅ Exists | ⚠️ Partial | ❌ Missing |
|----------|-------------|-----------|------------|-----------|
| KPI Bar | 9 | 3 | 2 | 4 |
| Breadth | 12 | 0 | 0 | 12 |
| Regime | 7 | 0 | 1 | 6 |
| Sector Rotation | 9 | 0 | 0 | 9 |
| Money Flow | 9 | 0 | 0 | 9 |
| Relative Strength | 8 | 0 | 0 | 8 |
| Industry Ranking | 11 | 0 | 0 | 11 |
| Heatmap | 6 | 0 | 0 | 6 |
| Market Leaders | 6 | 0 | 0 | 6 |
| Commentary | 6 | 0 | 1 | 5 |
| **TOTAL** | **83** | **3** | **4** | **76** |

**Only 3/83 fields (3.6%) have a dedicated backend runtime owner today.**
