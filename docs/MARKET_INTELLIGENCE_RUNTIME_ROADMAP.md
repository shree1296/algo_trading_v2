# Market Intelligence — Runtime Implementation Roadmap

## Architecture Decision

The Market Intelligence page requires **10 new backend engines** before it can be wired for production. This is NOT a wiring exercise — it is a **new subsystem implementation**.

## Implementation Order (Priority)

| Priority | Engine | Depends On | Widgets Enabled | Complexity |
|----------|--------|-----------|-----------------|------------|
| P0 | MarketFeedEnhancement (stock universe) | MarketCache | All engines | Medium |
| P1 | **BreadthEngine** | P0 | MarketBreadth, KPI Bar (AD) | High |
| P2 | **MarketRegimeEngine** | P1 (indices) | RegimeSummary, KPI Bar (Regime) | High |
| P3 | **CompositeStrengthEngine** | P1, P2 | KPI Bar (Strength) | Medium |
| P4 | **SentimentEngine** | P1, P2 | KPI Bar (Sentiment) | Medium |
| P5 | **SectorRotationEngine** | P0, P1 | SectorRotation | High |
| P6 | **MoneyFlowEngine** | P0 (tick data) | MoneyFlow, KPI Bar (Flow) | High |
| P7 | **RelativeStrengthEngine** | P0, P5 | RelativeStrength | Medium |
| P8 | **IndustryRankingEngine** | P0, P5, P7 | IndustryRanking | High |
| P9 | **HeatmapEngine** | P0 | MarketHeatmap | Medium |
| P10 | **MarketLeadersEngine** | P0, P1 | MarketLeaders | Medium |
| P11 | **MarketCommentaryEngine** | P1-P10 | MarketCommentary | High |

## Layer Architecture

Each engine follows the established pattern:
```
layerX_marketintel/
├── __init__.py
├── breadth_engine.py          # (P1) Engine
├── breadth_manager.py          # (P1) Manager
├── breadth_runtime.py          # (P1) Runtime
├── market_regime_engine.py     # (P2) Engine
├── market_regime_manager.py    # (P2) Manager
├── market_regime_runtime.py    # (P2) Runtime
├── strength_engine.py          # (P3) Engine
├── sentiment_engine.py         # (P4) Engine
├── sector_rotation_engine.py   # (P5) Engine
├── sector_rotation_manager.py  # (P5) Manager
├── sector_rotation_runtime.py  # (P5) Runtime
├── money_flow_engine.py        # (P6) Engine
├── money_flow_manager.py       # (P6) Manager
├── money_flow_runtime.py       # (P6) Runtime
├── relative_strength_engine.py # (P7) Engine
├── industry_ranking_engine.py  # (P8) Engine
├── heatmap_engine.py           # (P9) Engine
├── market_leaders_engine.py    # (P10) Engine
├── market_commentary_engine.py # (P11) Engine
└── market_commentary_manager.py# (P11) Manager
```

## Layer Definition

New layer number: `layer21_market_intelligence`

This distinguishes it from the trading pipeline layers (L1-L20) since Market Intelligence is a **read-only analytical subsystem** that observes market data without participating in the trading pipeline.

## Lifecycle Registration

Each engine + runtime pair follows the existing pattern:
1. `LifecycleManager` creates Engine → Manager → Runtime
2. Runtime subscribes to EventBus events
3. Runtime.initialize() → Manager.initialize()
4. ServiceRegistry registers runtime as `"breadth_runtime"`, `"market_regime_runtime"`, etc.
5. Later: `MarketIntelligenceService` subscribes to engine events as a projection layer

## Dependencies

```
MarketCache (Layer 1)
    ├── BreadthEngine
    │   ├── MarketRegimeEngine
    │   ├── CompositeStrengthEngine
    │   ├── SentimentEngine
    │   ├── MarketLeadersEngine
    │   └── HeatmapEngine
    │
    ├── SectorRotationEngine
    │   ├── RelativeStrengthEngine
    │   └── IndustryRankingEngine
    │
    └── MoneyFlowEngine
        └── MarketCommentaryEngine
```

## Timeline Estimate

| Phase | Engines | Estimated Effort |
|-------|---------|-----------------|
| Phase 1 | P0 (stock universe) | 2-3 days |
| Phase 2 | P1, P2 (breadth, regime) | 5-7 days |
| Phase 3 | P3, P4 (strength, sentiment) | 2-3 days |
| Phase 4 | P5, P6 (sector rotation, money flow) | 5-7 days |
| Phase 5 | P7, P8 (relative strength, industry ranking) | 3-5 days |
| Phase 6 | P9, P10 (heatmap, market leaders) | 3-5 days |
| Phase 7 | P11 (market commentary) | 3-5 days |
| Phase 8 | Projection layer + APIs + Frontend wiring | 3-5 days |

**Total estimated: 26-40 days**

## Production Readiness Milestones

| Milestone | Criteria |
|-----------|----------|
| M1: Stock Universe | Load all NSE equity tokens, maintain daily OHLC, publish TICK_UPDATE_EVENT for all |
| M2: Breadth Operational | 12 breadth fields published via BREADTH_UPDATED_EVENT |
| M3: Regime Operational | 7 regime fields published via MARKET_REGIME_EVENT |
| M4: Summary Operational | Composite strength + sentiment published via STRENGTH_UPDATED_EVENT / SENTIMENT_UPDATED_EVENT |
| M5: Sector Rotation Operational | 9 sector rotation fields published via SECTOR_ROTATION_UPDATED_EVENT |
| M6: Money Flow Operational | 9 money flow fields published via MONEY_FLOW_UPDATED_EVENT |
| M7: RS + Industry Operational | 8 RS fields + 11 industry fields published |
| M8: Heatmap + Leaders Operational | 6 heatmap + 6 leaders fields published |
| M9: Commentary Operational | 6 commentary fields published via MARKET_COMMENTARY_UPDATED_EVENT |
| M10: Full Page Wired | All 10 widgets receive live data from backend, validated, certified |
