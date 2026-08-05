# Market Intelligence — Engine Specification

## Overview

This document defines the 10 missing backend engines required for the Market Intelligence page. Each specification follows the established pattern: Engine → Manager → Runtime → EventBus → Projection → API.

---

## Engine 1: BreadthEngine

### Layer Assignment
`layer21_market_intelligence/breadth_engine.py`

### Responsibilities
Single owner of ALL market breadth metrics:
- Count advancers vs decliners from the equity universe
- Track 52-week highs and lows
- Compute stocks above 20 EMA, 50 EMA, 200 EMA
- Detect gap-up and gap-down openings
- Compute composite breadth score
- Compute average volume across universe

### Inputs
- `TICK_UPDATE_EVENT` — real-time price updates for all NSE equities
- MarketCache — current quotes for all symbols
- Daily OHLC history — maintained per symbol (needs new storage)

### Outputs
```python
@dataclass
class BreadthSnapshot:
    advancers: int
    decliners: int
    advance_decline_ratio: float
    new_highs_52w: int
    new_lows_52w: int
    above_20_ema: int
    above_50_ema: int
    above_200_ema: int
    gap_up: int
    gap_down: int
    breadth_score: float  # 0-100
    average_volume: float
    timestamp: str  # ISO
    total_universe: int
```

### Published Events
| Event | Payload | Frequency |
|-------|---------|-----------|
| `BREADTH_UPDATED_EVENT` | `BreadthSnapshot` | Every 60s (or on significant change) |

### Subscribed Events
| Event | Purpose |
|-------|---------|
| `TICK_UPDATE_EVENT` | Track price changes for EMA/gap classification |
| `MARKET_OPEN` | Reset daily counters |
| `MARKET_CLOSE` | Finalize daily snapshot |

### Dependencies
- `MarketCache` — symbol universe and current quotes
- `MarketState` — per-symbol OHLC history
- `EventBus` — publish/subscribe

### Fields Owned

| Frontend Field | Engine Field | Calculation |
|---------------|-------------|-------------|
| `advancers` | `advancers` | Count of stocks where current price > previous close |
| `decliners` | `decliners` | Count of stocks where current price < previous close |
| `advanceDeclineRatio` | `advance_decline_ratio` | advancers / max(decliners, 1) |
| `newHighs52w` | `new_highs_52w` | Count of stocks at 52-week high |
| `newLows52w` | `new_lows_52w` | Count of stocks at 52-week low |
| `above20Ema` | `above_20_ema` | Count of stocks where price > 20 EMA |
| `above50Ema` | `above_50_ema` | Count of stocks where price > 50 EMA |
| `above200Ema` | `above_200_ema` | Count of stocks where price > 200 EMA |
| `gapUp` | `gap_up` | Count of stocks where open > previous close * 1.005 |
| `gapDown` | `gap_down` | Count of stocks where open < previous close * 0.995 |
| `breadthScore` | `breadth_score` | Composite: (advancers_ratio + new_highs_ratio + ema_ratio) / 3 * 100 |
| `averageVolume` | `average_volume` | Mean volume across all traded stocks |

### Production Readiness Criteria
- [ ] Universe loaded from MarketCache
- [ ] 52-week high/low tracking with disk persistence
- [ ] EMA computation with configurable periods
- [ ] Gap detection with configurable threshold
- [ ] Composite score formula validated
- [ ] Event published reliably every 60s
- [ ] Error handling for missing data
- [ ] Backpressure handling for large universe

---

## Engine 2: MarketRegimeEngine

### Layer Assignment
`layer21_market_intelligence/market_regime_engine.py`

### Responsibilities
Single owner of ALL market regime classification:
- Classify current regime (Trending, Range, Volatile, Low Volatility, Breakout, Distribution, Accumulation, Expansion, Compression)
- Compute regime confidence score
- Track regime duration
- Accumulate supporting evidence
- Compute trend strength (ADX)
- Compute volatility regime
- Compute momentum

### Inputs
- `TICK_UPDATE_EVENT` — NIFTY and BANKNIFTY index prices
- MarketCache — index quotes

### Outputs
```python
@dataclass
class MarketRegimeSnapshot:
    regime: str  # Trending/Range/Volatile/Low Volatility/Breakout/Distribution/Accumulation/Expansion/Compression
    confidence: float  # 0-100
    duration: str  # e.g. "2h 15m" or "3 days"
    supporting_evidence: list[str]
    trend_strength: float  # ADX 0-100
    volatility: str  # LOW/NORMAL/HIGH/EXTREME
    momentum: str  # BULLISH/NEUTRAL/BEARISH
    timestamp: str
```

### Published Events
| Event | Payload | Frequency |
|-------|---------|-----------|
| `MARKET_REGIME_EVENT` | `MarketRegimeSnapshot` | On regime change or every 5 min |

### Subscribed Events
| Event | Purpose |
|-------|---------|
| `TICK_UPDATE_EVENT` | Track index prices |
| `MARKET_OPEN` | Reset duration tracking |

### Fields Owned

| Frontend Field | Engine Field | Calculation |
|---------------|-------------|-------------|
| `regime` | `regime` | Classification algorithm (see below) |
| `confidence` | `confidence` | Agreement between multiple regime indicators |
| `duration` | `duration` | Time since last regime change |
| `supportingEvidence` | `supporting_evidence` | List of factors that support the classification |
| `trendStrength` | `trend_strength` | ADX (Average Directional Index) |
| `volatility` | `volatility` | HV percentile classification |
| `momentum` | `momentum` | RSI + ROC composite |

### Regime Classification Algorithm
```
1. Compute ADX(14) on NIFTY daily
   - ADX > 25 → Trending
   - ADX < 20 → Range
   - ADX 20-25 → Transition

2. Compute BB(20,2) width relative to MA
   - Width > 1.5 * avg_width → Volatile
   - Width < 0.5 * avg_width → Low Volatility

3. Classify direction:
   - Price > 20 EMA AND ADX > 25 → Trending (Bull)
   - Price < 20 EMA AND ADX > 25 → Trending (Bear)
   - Price breaks above BB upper → Breakout
   - Price breaks below BB lower → Breakdown

4. Additional classifications:
   - Distribution: price falling from high with increasing volume
   - Accumulation: price rising from low with decreasing volume
   - Expansion: BB width expanding rapidly
   - Compression: BB width contracting

5. Confidence = weighted agreement score
   - ADX + BB + EMA alignment + Volume confirmation
```

---

## Engine 3: CompositeStrengthEngine

### Layer Assignment
`layer21_market_intelligence/strength_engine.py`

### Responsibilities
Single owner of the "Overall Strength" KPI metric:
- Composite breadth, regime, sentiment, and money flow into a single 0-100 score
- Provide strength breakdown by factor

### Inputs
- `BREADTH_UPDATED_EVENT` — breadth metrics
- `MARKET_REGIME_EVENT` — regime classification
- `SENTIMENT_UPDATED_EVENT` — sentiment metrics
- `MONEY_FLOW_UPDATED_EVENT` — money flow metrics

### Outputs
```python
@dataclass
class StrengthSnapshot:
    overall_strength: float  # 0-100
    breadth_contribution: float
    regime_contribution: float
    sentiment_contribution: float
    flow_contribution: float
    factors: dict[str, float]
    timestamp: str
```

### Events
| Event | Payload | Action |
|-------|---------|--------|
| `STRENGTH_UPDATED_EVENT` | `StrengthSnapshot` | Published when any input changes |

### Fields Owned
| Frontend Field | Engine Field | Formula |
|---------------|-------------|---------|
| `overallStrength` | `overall_strength` | 0.30*breadth_score + 0.25*regime_score + 0.25*sentiment_score + 0.20*flow_score |

---

## Engine 4: SentimentEngine

### Layer Assignment
`layer21_market_intelligence/sentiment_engine.py`

### Responsibilities
Single owner of market sentiment:
- Aggregate PCR, FII/DII flow, futures OI, options activity
- Classify market sentiment (Bullish/Bearish/Neutral/Extreme Fear/Extreme Greed)

### Inputs
- Options chain analytics (PCR)
- MoneyFlowEngine (FII/DII flow)
- Futures OI data

### Outputs
```python
@dataclass
class SentimentSnapshot:
    sentiment: str  # Bullish/Bearish/Neutral/ExtremeFear/ExtremeGreed
    pcr_sentiment: str
    flow_sentiment: str
    futures_sentiment: str
    composite_score: float  # 0-100 (0=extreme bearish, 100=extreme bullish)
    timestamp: str
```

### Events
| Event | Payload | Action |
|-------|---------|--------|
| `SENTIMENT_UPDATED_EVENT` | `SentimentSnapshot` | On significant change |

### Fields Owned
| Frontend Field | Engine Field | Source |
|---------------|-------------|--------|
| `marketSentiment` | `sentiment` | Composite of PCR, flow, futures |

---

## Engine 5: SectorRotationEngine

### Layer Assignment
`layer21_market_intelligence/sector_rotation_engine.py`

### Responsibilities
Single owner of ALL sector rotation metrics:
- Maintain sector classification (stock → sector mapping)
- Compute sector daily returns, momentum, relative strength
- Classify rotation status (Strong/Improving/Neutral/Weakening)
- Track institutional flow per sector
- Rank sectors

### Inputs
- `TICK_UPDATE_EVENT` — all equity prices
- Sector classification mapping (GICS or NSE sector)
- `BREADTH_UPDATED_EVENT` — for sector-level breadth

### Outputs
```python
@dataclass
class SectorRotationItem:
    rank: int
    sector: str
    today_return: float
    weekly_return: float
    relative_strength: float  # vs NIFTY
    momentum: float  # 5-day ROC
    money_flow: float  # net institutional flow
    leader: str  # top performing stock in sector
    status: str  # Strong/Improving/Neutral/Weakening
```

### Published Events
| Event | Payload | Frequency |
|-------|---------|-----------|
| `SECTOR_ROTATION_UPDATED_EVENT` | `list[SectorRotationItem]` | Every 5 min |

### Fields Owned
| Frontend Field | Engine Field | Calculation |
|---------------|-------------|-------------|
| `rank` | `rank` | Sort by composite score, assign rank |
| `sector` | `sector` | From sector classification mapping |
| `todayReturn` | `today_return` | (current_price / prev_close - 1) * 100 |
| `weeklyReturn` | `weekly_return` | (current_price / 5d_ago_close - 1) * 100 |
| `relativeStrength` | `relative_strength` | sector_return / nifty_return |
| `momentum` | `momentum` | 5-day ROC |
| `moneyFlow` | `money_flow` | Net institutional flow into sector |
| `leader` | `leader` | Stock with highest today_return in sector |
| `status` | `status` | Strong: RS>1.1 & momentum>0 / Improving: RS>1 & momentum>0 / Neutral: else / Weakening: RS<0.9 & momentum<0 |

### Sector Classification
- Needs a static mapping file: `data/sector_mapping.json`
- Format: `{"STOCK_SYMBOL": {"sector": "Banking", "industry": "Private Bank"}}`
- Source: NSE sector classification or GICS mapping

---

## Engine 6: MoneyFlowEngine

### Layer Assignment
`layer21_market_intelligence/money_flow_engine.py`

### Responsibilities
Single owner of ALL money flow metrics:
- Classify trades as institutional vs retail (by volume/size heuristics)
- Compute FII flow proxy (block deals, large trades)
- Compute DII flow proxy
- Track net buyers/sellers
- Aggregate flow by sector
- Detect volume surges
- Compute capital rotation metric

### Inputs
- `TICK_UPDATE_EVENT` — price and volume data
- NSE bulk deal data (FII/DII disclosure)
- Block deal feed

### Outputs
```python
@dataclass
class MoneyFlowSnapshot:
    institutional_flow: float  # net ₹ Cr
    retail_flow: float
    fii: float  # net ₹ Cr
    dii: float
    net_buyers: int
    net_sellers: int
    volume_surge: float  # multiple of avg volume
    capital_rotation: float  # ₹ Cr rotated
    sector_flow: list[dict]  # [{sector, flow}]
    timestamp: str
```

### Published Events
| Event | Payload | Frequency |
|-------|---------|-----------|
| `MONEY_FLOW_UPDATED_EVENT` | `MoneyFlowSnapshot` | Every 5 min |

### Fields Owned
| Frontend Field | Engine Field | Calculation |
|---------------|-------------|-------------|
| `institutionalFlow` | `institutional_flow` | Aggregated large trades (₹ > 10L) |
| `retailFlow` | `retail_flow` | Aggregated small trades (₹ < 10L) |
| `fii` | `fii` | FII disclosed trades |
| `dii` | `dii` | DII disclosed trades |
| `netBuyers` | `net_buyers` | Count of net buying symbols |
| `netSellers` | `net_sellers` | Count of net selling symbols |
| `volumeSurge` | `volume_surge` | current_volume / avg_20d_volume |
| `capitalRotation` | `capital_rotation` | Sum of absolute turnover |
| `sectorFlow` | `sector_flow` | Flow aggregated by sector |

---

## Engine 7: RelativeStrengthEngine

### Layer Assignment
`layer21_market_intelligence/relative_strength_engine.py`

### Responsibilities
Single owner of industry relative strength:
- Compute RS = (industry return) / (benchmark return) over 1d, 5d, 20d
- Rank industries by RS score
- Compute industry momentum and volume
- Classify industry trend

### Inputs
- Sector classification data
- `TICK_UPDATE_EVENT` — equity prices
- Benchmark index prices (NIFTY)

### Outputs
```python
@dataclass
class RelativeStrengthItem:
    rank: int
    industry: str
    strength: float  # composite RS score 0-100
    momentum: float  # 5-day return %
    volume: float  # relative volume
    trend: str  # Up/Down/Sideways
    leadership: float  # 0-100
    score: float  # composite 0-100
```

### Published Events
| Event | Payload |
|-------|---------|
| `RELATIVE_STRENGTH_UPDATED_EVENT` | `list[RelativeStrengthItem]` |

### Fields Owned
| Frontend Field | Engine Field | Calculation |
|---------------|-------------|-------------|
| `rank` | `rank` | Sort by score, assign rank |
| `industry` | `industry` | From sector mapping |
| `strength` | `strength` | Normalized RS over 1d, 5d, 20d |
| `momentum` | `momentum` | 5-day industry return |
| `volume` | `volume` | Total industry volume |
| `trend` | `trend` | Up if strength > 60, Down if < 40, else Sideways |
| `leadership` | `leadership` | Industry concentration in top performers |
| `score` | `score` | 0.40*strength + 0.30*momentum + 0.15*volume + 0.15*leadership |

---

## Engine 8: IndustryRankingEngine

### Layer Assignment
`layer21_market_intelligence/industry_ranking_engine.py`

### Responsibilities
Single owner of industry ranking:
- Compute multi-timeframe returns (daily, weekly, monthly)
- Compute RS, momentum, breadth, money flow per industry
- Assign rating (A/B/C/D/E)
- Rank by composite score

### Inputs
- Sector classification data
- Equity prices and volumes
- Breadth data per industry

### Outputs
```python
@dataclass
class IndustryRankingItem:
    industry: str
    market_cap: float  # total Cr
    daily_percent: float
    weekly_percent: float
    monthly_percent: float
    rs: float  # relative strength 0-100
    momentum: float  # 0-100
    breadth: float  # 0-1 (advancers/total)
    money_flow: float  # net flow
    trend: str  # Up/Down/Sideways
    rating: str  # A/B/C/D/E
```

### Published Events
| Event | Payload |
|-------|---------|
| `INDUSTRY_RANKING_UPDATED_EVENT` | `list[IndustryRankingItem]` |

### Fields Owned
| Frontend Field | Engine Field | Calculation |
|---------------|-------------|-------------|
| `industry` | `industry` | From sector mapping |
| `marketCap` | `market_cap` | Sum of constituent market caps |
| `dailyPercent` | `daily_percent` | Today's % change |
| `weeklyPercent` | `weekly_percent` | 5-day % change |
| `monthlyPercent` | `monthly_percent` | 20-day % change |
| `rs` | `rs` | industry_return / benchmark_return normalized |
| `momentum` | `momentum` | ROC composite |
| `breadth` | `breadth` | advancers / total in industry |
| `moneyFlow` | `money_flow` | Net flow into industry |
| `trend` | `trend` | Up/Down/Sideways |
| `rating` | `rating` | A: score>=80, B: >=60, C: >=40, D: >=20, E: <20 |

---

## Engine 9: HeatmapEngine

### Layer Assignment
`layer21_market_intelligence/heatmap_engine.py`

### Responsibilities
Single owner of heatmap rendering data:
- Aggregate stock prices by sector
- Compute daily change per stock
- Assign market cap weights
- Compute color values (backend supplies RGB/hex, not frontend)

### Inputs
- `TICK_UPDATE_EVENT` — equity prices
- Sector classification
- Market cap data

### Outputs
```python
@dataclass
class HeatmapItem:
    symbol: str
    sector: str
    market_cap: float
    daily_change: float
    volume: float
    color: str  # hex color, e.g. "#22C55E" or "#EF4444"
```

### Published Events
| Event | Payload | Frequency |
|-------|---------|-----------|
| `HEATMAP_UPDATED_EVENT` | `list[HeatmapItem]` | Every 60s |

### Color Computation (Backend Owned)
```python
def compute_color(daily_change: float, max_change: float) -> str:
    intensity = min(abs(daily_change) / max(max_change, 0.01), 1.0)
    if daily_change >= 0:
        # Green: #22C55E (intense) → #166534 (light)
        return lerp_color("#166534", "#22C55E", intensity)
    else:
        # Red: #EF4444 (intense) → #7F1D1D (light)
        return lerp_color("#7F1D1D", "#EF4444", intensity)
```

---

## Engine 10: MarketLeadersEngine

### Layer Assignment
`layer21_market_intelligence/market_leaders_engine.py`

### Responsibilities
Single owner of market leaders:
- Track 52-week highs/lows
- Track intraday highs/lows
- Detect strong breakouts (volume + price)
- Detect weak breakdowns

### Inputs
- `TICK_UPDATE_EVENT` — equity prices
- Daily OHLC history

### Outputs
```python
@dataclass
class MarketLeadersSnapshot:
    highs_52w: list[dict]  # [{symbol, price, volume}]
    lows_52w: list[dict]
    intraday_highs: list[dict]  # [{symbol, price, change}]
    intraday_lows: list[dict]
    strong_breakouts: list[dict]  # [{symbol, price, volume}]
    weak_breakdowns: list[dict]
    timestamp: str
```

---

## Engine 11: MarketCommentaryEngine

### Layer Assignment
`layer21_market_intelligence/market_commentary_engine.py`

### Responsibilities
Single owner of market commentary:
- Aggregate all market intelligence data
- Generate natural language commentary using template-based approach
- Provide market outlook

### Inputs
- `BREADTH_UPDATED_EVENT`
- `MARKET_REGIME_EVENT`
- `SECTOR_ROTATION_UPDATED_EVENT`
- `MONEY_FLOW_UPDATED_EVENT`
- `STRENGTH_UPDATED_EVENT`
- `SENTIMENT_UPDATED_EVENT`

### Outputs
```python
@dataclass
class MarketCommentarySnapshot:
    regime: str
    summary: str
    sector_highlights: list[dict]  # [{sector, note}]
    money_flow_note: str
    breadth_note: str
    outlook: str
    timestamp: str
```

### Commentary Templates
```
Summary: "The market is in a {regime} phase with {breadth_score}% breadth. 
         {strength_label} strength at {strength}%."
         
Sector:  "{sector} is the top performer ({return}%), driven by {leader}."
         "{sector} is weakening with {flow} outflow."

Flow:    "FIIs are {net_buy/sell}ing ₹{amount}Cr. {institutional} flow."

Breadth: "{advancers} advances vs {decliners} declines. {ratio} ratio."

Outlook: "{regime_outlook} with {confidence}% confidence."
```

---

## Contract Definitions

### New Contracts for `backend_v2/core/contracts/`

```python
# backend_v2/core/contracts/breadth.py
@dataclass
class BreadthSnapshot:
    advancers: int
    decliners: int
    advance_decline_ratio: float
    new_highs_52w: int
    new_lows_52w: int
    above_20_ema: int
    above_50_ema: int
    above_200_ema: int
    gap_up: int
    gap_down: int
    breadth_score: float
    average_volume: float
    total_universe: int
    timestamp: str

# backend_v2/core/contracts/market_regime.py
@dataclass
class MarketRegimeSnapshot:
    regime: str
    confidence: float
    duration: str
    supporting_evidence: list[str]
    trend_strength: float
    volatility: str
    momentum: str
    timestamp: str

# backend_v2/core/contracts/sector_rotation.py
@dataclass
class SectorRotationItem:
    rank: int
    sector: str
    today_return: float
    weekly_return: float
    relative_strength: float
    momentum: float
    money_flow: float
    leader: str
    status: str

# backend_v2/core/contracts/money_flow.py
@dataclass
class MoneyFlowSnapshot:
    institutional_flow: float
    retail_flow: float
    fii: float
    dii: float
    net_buyers: int
    net_sellers: int
    volume_surge: float
    capital_rotation: float
    sector_flow: list[dict]
    timestamp: str

# backend_v2/core/contracts/strength.py
@dataclass
class StrengthSnapshot:
    overall_strength: float
    factors: dict[str, float]
    timestamp: str

# backend_v2/core/contracts/sentiment.py
@dataclass
class SentimentSnapshot:
    sentiment: str
    composite_score: float
    timestamp: str

# backend_v2/core/contracts/heatmap.py
@dataclass
class HeatmapItem:
    symbol: str
    sector: str
    market_cap: float
    daily_change: float
    volume: float
    color: str

# backend_v2/core/contracts/market_leaders.py
@dataclass
class MarketLeadersSnapshot:
    highs_52w: list[dict]
    lows_52w: list[dict]
    intraday_highs: list[dict]
    intraday_lows: list[dict]
    strong_breakouts: list[dict]
    weak_breakdowns: list[dict]
    timestamp: str

# backend_v2/core/contracts/market_commentary.py
@dataclass
class MarketCommentarySnapshot:
    regime: str
    summary: str
    sector_highlights: list[dict]
    money_flow_note: str
    breadth_note: str
    outlook: str
    timestamp: str
```

## Validation Checklist (per engine)

| Check | Criteria |
|-------|----------|
| Single ownership | Every field has exactly one engine owner |
| EventBus lineage | Published events traceable to MarketCache/TICK_UPDATE |
| Runtime lifecycle | initialize() subscribes to events, stop() unsubscribes |
| No frontend calculation | All color, score, ranking computed in engine |
| No placeholder data | Missing data returns explicit error, not fabricated value |
| Production monitoring | Runtime health check, latency tracking, event count |
| Error handling | Graceful degradation if input data unavailable |
| Replay protection | Idempotent event processing |
