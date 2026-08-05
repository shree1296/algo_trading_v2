# Market Intelligence — EventBus Specification

## EventBus Architecture

The Market Intelligence subsystem introduces 10 new EventBus events. Each event follows the established pattern:
- **Publisher**: A single engine (verified single ownership)
- **Subscribers**: Projection service(s), memory, monitoring
- **Payload**: Strongly typed dataclass from `backend_v2/core/contracts/`

---

## New Event Definitions

### 1. `BREADTH_UPDATED_EVENT`

| Property | Value |
|----------|-------|
| **Publisher** | `BreadthEngine` (Layer 21) |
| **Subscribers** | `MarketIntelligenceService`, `MarketMemoryRuntime`, `Monitoring` |
| **Payload Type** | `BreadthSnapshot` |
| **Frequency** | Every 60 seconds |
| **Idempotent** | Yes — same data produces same event |
| **Criticality** | HIGH — drives 2 widgets (KPI Bar AD, MarketBreadth) |

**Payload Schema:**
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
    breadth_score: float
    average_volume: float
    total_universe: int
    timestamp: str  # ISO 8601
    engine_version: str  # "1.0.0"
    latency_ms: float  # time to compute
```

---

### 2. `MARKET_REGIME_EVENT`

| Property | Value |
|----------|-------|
| **Publisher** | `MarketRegimeEngine` (Layer 21) |
| **Subscribers** | `MarketIntelligenceService`, `MarketMemoryRuntime`, `StrategySelector`, `Monitoring` |
| **Payload Type** | `MarketRegimeSnapshot` |
| **Frequency** | On regime change, or every 5 minutes |
| **Idempotent** | No — only published when regime changes |
| **Criticality** | HIGH — drives 3 widgets (KPI Bar Regime, RegimeSummary, Commentary) |

**Payload Schema:**
```python
@dataclass
class MarketRegimeSnapshot:
    regime: str
    # One of: Trending (Bull), Trending (Bear), Range, Volatile,
    #         Low Volatility, Breakout, Distribution, Accumulation,
    #         Expansion, Compression
    confidence: float  # 0.0 - 100.0
    duration: str  # Human-readable: "2h 15m", "3 days"
    supporting_evidence: list[str]
    # Examples: ["ADX(14) = 32 (Trending)", "BB width = 1.8x avg (Expanding)",
    #            "Volume confirms breakout", "RSI = 68 (not overbought)"]
    trend_strength: float  # ADX value 0-100
    volatility: str  # LOW / NORMAL / HIGH / EXTREME
    momentum: str  # BULLISH / NEUTRAL / BEARISH
    timestamp: str
    previous_regime: str | None  # What regime was before this change
    days_in_regime: float  # Duration in days
```

---

### 3. `SECTOR_ROTATION_UPDATED_EVENT`

| Property | Value |
|----------|-------|
| **Publisher** | `SectorRotationEngine` (Layer 21) |
| **Subscribers** | `MarketIntelligenceService`, `Monitoring` |
| **Payload Type** | `list[SectorRotationItem]` |
| **Frequency** | Every 5 minutes |
| **Idempotent** | Yes |
| **Criticality** | HIGH — drives SectorRotation widget |

**Payload Schema:**
```python
@dataclass
class SectorRotationItem:
    rank: int  # 1-based, backend assigns
    sector: str
    today_return: float  # %
    weekly_return: float  # %
    relative_strength: float  # vs NIFTY
    momentum: float  # 5-day ROC %
    money_flow: float  # net ₹ Cr
    leader: str  # symbol
    status: str  # Strong / Improving / Neutral / Weakening
```

---

### 4. `MONEY_FLOW_UPDATED_EVENT`

| Property | Value |
|----------|-------|
| **Publisher** | `MoneyFlowEngine` (Layer 21) |
| **Subscribers** | `MarketIntelligenceService`, `SentimentEngine`, `CompositeStrengthEngine`, `Monitoring` |
| **Payload Type** | `MoneyFlowSnapshot` |
| **Frequency** | Every 5 minutes |
| **Idempotent** | Yes |
| **Criticality** | HIGH — drives 2 widgets (KPI Bar Flow, MoneyFlow) |

**Payload Schema:**
```python
@dataclass
class MoneyFlowSnapshot:
    institutional_flow: float  # net ₹ Cr
    retail_flow: float  # net ₹ Cr
    fii: float  # net ₹ Cr
    dii: float  # net ₹ Cr
    net_buyers: int  # count of symbols
    net_sellers: int  # count of symbols
    volume_surge: float  # multiple of 20d avg
    capital_rotation: float  # total ₹ Cr rotated
    sector_flow: list[dict]  # [{"sector": "Banking", "flow": 123.45}]
    timestamp: str
```

---

### 5. `STRENGTH_UPDATED_EVENT`

| Property | Value |
|----------|-------|
| **Publisher** | `CompositeStrengthEngine` (Layer 21) |
| **Subscribers** | `MarketIntelligenceService`, `Monitoring` |
| **Payload Type** | `StrengthSnapshot` |
| **Frequency** | When any input changes |
| **Idempotent** | Yes |
| **Criticality** | MEDIUM — drives KPI Bar Strength |

**Payload Schema:**
```python
@dataclass
class StrengthSnapshot:
    overall_strength: float  # 0-100
    breadth_contribution: float
    regime_contribution: float
    sentiment_contribution: float
    flow_contribution: float
    factors: dict[str, float]  # Breakdown by factor
    timestamp: str
```

---

### 6. `SENTIMENT_UPDATED_EVENT`

| Property | Value |
|----------|-------|
| **Publisher** | `SentimentEngine` (Layer 21) |
| **Subscribers** | `MarketIntelligenceService`, `CompositeStrengthEngine`, `Monitoring` |
| **Payload Type** | `SentimentSnapshot` |
| **Frequency** | On significant change |
| **Idempotent** | Yes |
| **Criticality** | MEDIUM — drives KPI Bar Sentiment |

**Payload Schema:**
```python
@dataclass
class SentimentSnapshot:
    sentiment: str  # Bullish / Bearish / Neutral / ExtremeFear / ExtremeGreed
    pcr_sentiment: str
    flow_sentiment: str
    futures_sentiment: str
    composite_score: float  # 0-100 (0=extreme bearish, 100=extreme bullish)
    timestamp: str
```

---

### 7. `RELATIVE_STRENGTH_UPDATED_EVENT`

| Property | Value |
|----------|-------|
| **Publisher** | `RelativeStrengthEngine` (Layer 21) |
| **Subscribers** | `MarketIntelligenceService`, `IndustryRankingEngine`, `Monitoring` |
| **Payload Type** | `list[RelativeStrengthItem]` |
| **Frequency** | Every 5 minutes |
| **Idempotent** | Yes |
| **Criticality** | MEDIUM — drives RelativeStrength widget |

**Payload Schema:**
```python
@dataclass
class RelativeStrengthItem:
    rank: int
    industry: str
    strength: float  # 0-100
    momentum: float  # %
    volume: float  # relative volume
    trend: str  # Up / Down / Sideways
    leadership: float  # 0-100
    score: float  # 0-100 composite
```

---

### 8. `INDUSTRY_RANKING_UPDATED_EVENT`

| Property | Value |
|----------|-------|
| **Publisher** | `IndustryRankingEngine` (Layer 21) |
| **Subscribers** | `MarketIntelligenceService`, `Monitoring` |
| **Payload Type** | `list[IndustryRankingItem]` |
| **Frequency** | Every 5 minutes |
| **Idempotent** | Yes |
| **Criticality** | MEDIUM — drives IndustryRanking widget |

**Payload Schema:**
```python
@dataclass
class IndustryRankingItem:
    industry: str
    market_cap: float  # Cr
    daily_percent: float
    weekly_percent: float
    monthly_percent: float
    rs: float  # 0-100
    momentum: float  # %
    breadth: float  # 0-1
    money_flow: float  # net ₹ Cr
    trend: str  # Up / Down / Sideways
    rating: str  # A / B / C / D / E
```

---

### 9. `HEATMAP_UPDATED_EVENT`

| Property | Value |
|----------|-------|
| **Publisher** | `HeatmapEngine` (Layer 21) |
| **Subscribers** | `MarketIntelligenceService`, `Monitoring` |
| **Payload Type** | `list[HeatmapItem]` |
| **Frequency** | Every 60 seconds |
| **Idempotent** | Yes |
| **Criticality** | LOW — drives Heatmap widget |

**Payload Schema:**
```python
@dataclass
class HeatmapItem:
    symbol: str
    sector: str
    market_cap: float  # Total Cr
    daily_change: float  # %
    volume: float
    color: str  # hex color, backend computed
```

---

### 10. `MARKET_COMMENTARY_UPDATED_EVENT`

| Property | Value |
|----------|-------|
| **Publisher** | `MarketCommentaryEngine` (Layer 21) |
| **Subscribers** | `MarketIntelligenceService`, `Monitoring` |
| **Payload Type** | `MarketCommentarySnapshot` |
| **Frequency** | Every 5 minutes |
| **Idempotent** | Yes |
| **Criticality** | LOW — drives MarketCommentary widget |

**Payload Schema:**
```python
@dataclass
class MarketCommentarySnapshot:
    regime: str
    summary: str
    sector_highlights: list[dict]  # [{"sector": "Banking", "note": "up 2.3%"}]
    money_flow_note: str
    breadth_note: str
    outlook: str
    timestamp: str
```

---

## Event Dependency Graph

```
TICK_UPDATE_EVENT (Layer 1)
    │
    ├──→ BreadthEngine
    │       │
    │       ├──→ BREADTH_UPDATED_EVENT
    │       │       │
    │       │       ├──→ CompositeStrengthEngine
    │       │       ├──→ MarketCommentaryEngine
    │       │       └──→ MarketIntelligenceService
    │       │
    │       └──→ MarketLeadersEngine
    │               │
    │               └──→ MARKET_LEADERS_UPDATED_EVENT
    │                       │
    │                       └──→ MarketIntelligenceService
    │
    ├──→ MarketRegimeEngine
    │       │
    │       ├──→ MARKET_REGIME_EVENT
    │       │       │
    │       │       ├──→ CompositeStrengthEngine
    │       │       ├──→ MarketCommentaryEngine
    │       │       └──→ MarketIntelligenceService
    │       │
    │       └──→ SentimentEngine
    │               │
    │               └──→ SENTIMENT_UPDATED_EVENT
    │                       │
    │                       ├──→ CompositeStrengthEngine
    │                       └──→ MarketIntelligenceService
    │
    ├──→ SectorRotationEngine
    │       │
    │       ├──→ SECTOR_ROTATION_UPDATED_EVENT
    │       │       │
    │       │       ├──→ MarketIntelligenceService
    │       │       ├──→ RelativeStrengthEngine
    │       │       └──→ IndustryRankingEngine
    │       │
    │       └──→ MoneyFlowEngine
    │               │
    │               ├──→ MONEY_FLOW_UPDATED_EVENT
    │               │       │
    │               │       ├──→ CompositeStrengthEngine
    │               │       ├──→ SentimentEngine
    │               │       ├──→ MarketCommentaryEngine
    │               │       └──→ MarketIntelligenceService
    │               │
    │               └──→ HeatmapEngine
    │                       │
    │                       └──→ HEATMAP_UPDATED_EVENT
    │                               │
    │                               └──→ MarketIntelligenceService
    │
    └──→ MarketIntelligenceService (Final Projection)
            │
            └──→ REST / WebSocket API → Frontend
```

## Event Validation Rules

| Rule | Description |
|------|-------------|
| **Single Publisher** | Each event type has exactly one publisher engine |
| **Strongly Typed** | Every event payload is a dataclass with typed fields |
| **Timestamp Required** | Every payload includes ISO 8601 timestamp |
| **Idempotent** | Duplicate events produce the same state |
| **Replayable** | Late subscribers can catch up on missed events |
| **No Fabrication** | If engine cannot compute → no event published |
| **Error Events** | Engines can publish ERROR events with diagnostic info |

## EventBus Registration

```python
# In each Engine's initialize() method:
self.bus.subscribe("TICK_UPDATE_EVENT", self._on_tick)

# In each Manager's event handler:
def _on_tick(self, payload: Tick) -> None:
    result = self._compute(payload)
    self.bus.publish("BREADTH_UPDATED_EVENT", result)

# In MarketIntelligenceService (later):
self.bus.subscribe("BREADTH_UPDATED_EVENT", self._on_breadth)
self.bus.subscribe("MARKET_REGIME_EVENT", self._on_regime)
# ...
```

## Monitoring Integration

Each engine should report:
- Events published count
- Events received count
- Last event timestamp
- Processing latency (p99, p95, p50)
- Error count
- Health status via `service_registry_snapshot()`
