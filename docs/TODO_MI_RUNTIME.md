# Market Intelligence Runtime Implementation — TODO Tracker

Approved plan order (dependencies minimized):

## WS4 — Sector Rotation Upgrade (foundational sector layer)
- [ ] Create `backend_v2/market_intelligence/sector_index_registry.py` (dynamic registry from instruments.csv)
- [ ] Remove static `sector_registry.py` usage from SectorRotationEngine
- [ ] Fix `market_cache.get()` -> `get_quote()` in SectorRotationEngine
- [ ] Remove fabricated money_flow proxy from SectorRotationEngine
- [ ] Subscribe NIFTY sector index tokens in market feed
- [ ] Re-verify SectorRotationManager/Runtime wiring

## WS5 — RelativeStrengthEngine
- [ ] Contract: `core/contracts/market_relative_strength.py`
- [ ] Engine: `relative_strength_engine.py`
- [ ] Manager: `relative_strength_manager.py`
- [ ] Runtime: `relative_strength_runtime.py`
- [ ] Wire into service / router / mapper / application.py / runtime_debug

## WS6 — MoneyFlowEngine
- [ ] Contract: `core/contracts/market_money_flow.py`
- [ ] Engine: `money_flow_engine.py` (FII/DII = null runtime limitation)
- [ ] Manager: `money_flow_manager.py`
- [ ] Runtime: `money_flow_runtime.py`
- [ ] Wire into service / router / mapper / application.py / runtime_debug

## WS7 — IndustryRankingEngine
- [ ] Contract: `core/contracts/market_industry_ranking.py`
- [ ] Engine: `industry_ranking_engine.py` (consumes SectorRotation + RelativeStrength + MoneyFlow)
- [ ] Manager: `industry_ranking_manager.py`
- [ ] Runtime: `industry_ranking_runtime.py`
- [ ] Wire into service / router / mapper / application.py / runtime_debug

## WS8 — HeatmapEngine
- [ ] Contract: `core/contracts/market_heatmap.py` (backend-supplied color/normalized/intensity)
- [ ] Engine: `heatmap_engine.py`
- [ ] Manager: `heatmap_manager.py`
- [ ] Runtime: `heatmap_runtime.py`
- [ ] Wire into service / router / mapper / application.py / runtime_debug
- [ ] Frontend: MarketHeatmap.tsx renders `item.color` (minimal wiring change)

## WS9 — MarketLeadersEngine
- [ ] Contract: `core/contracts/market_leaders.py`
- [ ] Engine: `market_leaders_engine.py`
- [ ] Manager: `market_leaders_manager.py`
- [ ] Runtime: `market_leaders_runtime.py`
- [ ] Wire into service / router / mapper / application.py / runtime_debug

## WS10 — MarketCommentaryEngine (last)
- [ ] Contract: `core/contracts/market_commentary.py`
- [ ] Engine: `market_commentary_engine.py` (synthesizes all prior engines)
- [ ] Manager: `market_commentary_manager.py`
- [ ] Runtime: `market_commentary_runtime.py`
- [ ] Wire into service / router / mapper / application.py / runtime_debug

## Cross-cutting
- [ ] Update `market_intelligence_service.py` (cache + getters + summary moneyFlow)
- [ ] Update `market_intelligence_router.py` (replace NOT_IMPLEMENTED endpoints)
- [ ] Update `market_intelligence_mapper.py` (camelCase map functions)
- [ ] Update `backend_v2/core/application.py` (register + start/stop all runtimes)
- [ ] Update `backend_v2/api/routes/runtime_debug.py` (MI runtime endpoint)
- [ ] Create `verify_mi_runtime.py` validation script
- [ ] Create `MARKET_INTELLIGENCE_DEPENDENCY_GRAPH.md`
- [ ] Create `MARKET_INTELLIGENCE_RUNTIME_IMPLEMENTATION_REPORT.md`

