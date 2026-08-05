# Market Intelligence Backend Wiring — Implementation Tracker (V2)

Approved plan (one engine full-stack completed and certified before next).

## WS5 — RelativeStrengthEngine (engine/manager/runtime EXIST — need wiring)
- [ ] Wire into market_intelligence_service.py (getter + event cache)
- [ ] Add mapper map_relative_strength_response
- [ ] Replace router /market/relative-strength placeholder
- [ ] Register relative_strength_runtime in application.py
- [ ] Validate + certify

## WS6 — MoneyFlowEngine (engine/manager/runtime CREATED)
- [ ] Wire into market_intelligence_service.py (getter + summary moneyFlow + event cache)
- [ ] Add mapper map_money_flow_response
- [ ] Replace router /market/money-flow placeholder
- [ ] Register money_flow_runtime in application.py
- [ ] Validate + certify

## WS7 — IndustryRankingEngine (engine/manager/runtime CREATED)
- [ ] Wire into market_intelligence_service.py (getter + event cache)
- [ ] Add mapper map_industry_ranking_response
- [ ] Replace router /market/industry-ranking placeholder
- [ ] Register industry_ranking_runtime in application.py
- [ ] Validate + certify

## WS8 — HeatmapEngine (projection engine — MISSING)
- [ ] Contract: core/contracts/market_heatmap.py (backend-supplied color/intensity/weight)
- [ ] Engine: heatmap_engine.py (projects Composite/SectorRotation/RS/MoneyFlow; owns layout+color+weight only)
- [ ] Manager: heatmap_manager.py (HEATMAP_UPDATED_EVENT)
- [ ] Runtime: heatmap_runtime.py
- [ ] Wire service/mapper/router/application
- [ ] Frontend: MarketHeatmap.tsx renders item.color (minimal wiring change)
- [ ] Validate + certify

## WS9 — MarketLeadersEngine (MISSING)
- [ ] Contract: core/contracts/market_leaders.py
- [ ] Engine: market_leaders_engine.py (top gainers/losers/volume/OI leaders; 52w from price_history_store; breakout/breakdown consumed/projected not invented)
- [ ] Manager: market_leaders_manager.py (MARKET_LEADERS_UPDATED_EVENT)
- [ ] Runtime: market_leaders_runtime.py
- [ ] Wire service/mapper/router/application
- [ ] Validate + certify

## WS10 — MarketCommentaryEngine (synthesizer — MISSING)
- [ ] Contract: core/contracts/market_commentary.py
- [ ] Engine: market_commentary_engine.py (synthesizes all engines; ZERO hardcoded commentary)
- [ ] Manager: market_commentary_manager.py (MARKET_COMMENTARY_UPDATED_EVENT)
- [ ] Runtime: market_commentary_runtime.py
- [ ] Wire service/mapper/router/application
- [ ] Validate + certify

## Cross-cutting
- [ ] Update contracts/__init__.py exports
- [ ] Add /debug/market-intelligence-runtime endpoint in runtime_debug.py
- [ ] Frontend null-safety (MoneyFlow FII/DII, IndustryRanking marketCap) + machine-readable runtime limitation metadata
- [ ] Extend verify_mi_wiring.py (imports, endpoint resolution, no-placeholder check, EventBus ownership)
- [ ] Generate MARKET_INTELLIGENCE_BACKEND_WIRING_REPORT.md

