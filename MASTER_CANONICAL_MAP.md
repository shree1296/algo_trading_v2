# MASTER CANONICAL MAP — Single Source of Truth

**Status:** 🧊 FROZEN. This is the authoritative map of every canonical/deprecated module, its owner, bootstrap method, consumers, and migration status. Before creating or modifying any module, consult this map. Architecture disputes are resolved here and in `docs/ARCHITECTURE_BASELINE.md`.

**Legend**
- **Canonical** = the module to use.
- **Deprecated** = legacy/duplicate; do not import; scheduled for removal after importers verified.
- **Owner** = owning layer/directory.
- **Bootstrap** = how it enters the runtime (`_bootstrap_layer[N]` or wiring).
- **Used By** = known consumers.
- **Migration** = 🔄 live, 🎯 target, ✅ migrated, ⚠ duplicate to remove, 🆕 to create.

---

## BOOT

```
root launch.py
   → backend_v2.launch.main()
       → application.create_app()
           → LifecycleManager.bootstrap()
```

| Module | Canonical | Deprecated | Owner | Bootstrap | Used By | Migration |
|--------|-----------|------------|-------|-----------|---------|-----------|
| `launch.py` (root) | ✅ | — | root | `python launch.py` | operator | ✅ |
| `backend_v2.launch` | ✅ | — | backend_v2 | `launch.main()` | root launch | ✅ |
| `core/application.py` | ✅ | — | core | `create_app()` | launcher | ✅ |
| `core/lifecycle.py` | ✅ | — | core | `LifecycleManager.bootstrap()` | application lifespan | ✅ |
| `core/application_lifecycle.py` | ✅ | — | core | `app_lifecycle` | application | ✅ |
| `restart_backend.py` / `restart_server.py` / `live_event_loop.py` / `execution_engine.py` (root) | ❌ | ⚠ | root | — | operator scripts | ⚠ obsolete → archive |

## DI

| Module | Canonical | Deprecated | Owner | Bootstrap | Used By | Migration |
|--------|-----------|------------|-------|-----------|---------|-----------|
| `core/dependency_container.py` | ✅ | — | core | `LifecycleManager.bootstrap()` | all layers | ✅ |
| `core/registry.py` | ✅ | — | core | `LifecycleManager.bootstrap()` | all layers | ✅ |
| `core/dependencies.py` | ✅ | duplicate `get_execution_manager` (BEFORE) | core | providers | routers/layers | ⚠ remove duplicate (P0) |

## EVENT BUS

| Module | Canonical | Deprecated | Owner | Bootstrap | Used By | Migration |
|--------|-----------|------------|-------|-----------|---------|-----------|
| `core/event_bus.py` (`EventBus`, `event_bus`) | ✅ (runtime transport) | — | core | `_bootstrap_layer1` | all layers, services, websocket | ✅ |
| `eventbus/` (enterprise facade) | ✅ (additive wrapper) | — | eventbus | `get_enterprise_event_bus()` | opt-in consumers | 🔄 hardening layer |

## SCHEDULER

| Module | Canonical | Deprecated | Owner | Bootstrap | Used By | Migration |
|--------|-----------|------------|-------|-----------|---------|-----------|
| `layer2_runtime/scheduler.py` | ✅ | — | Layer 2 | `_bootstrap_layer2` → `"scheduler"` | runtime, scheduler_runtime | ✅ |
| `layer2_runtime/scheduler_runtime.py` | ✅ | — | Layer 2 | `_bootstrap_layer2` (register_jobs) | runtime | ✅ |
| `engines/scheduler.py` | ❌ | ⚠ | engines | — (not bootstrapped) | none (verify) | ⚠ duplicate → remove |

## EXECUTION COORDINATOR

| Module | Canonical | Deprecated | Owner | Bootstrap | Used By | Migration |
|--------|-----------|------------|-------|-----------|---------|-----------|
| `layer2_runtime/execution_coordinator.py` | ✅ | — | Layer 2 | `get_execution_coordinator()` | deps.py | ✅ |
| `engines/execution_coordinator.py` | ❌ | ⚠ | engines | — | `tests/engines/test_execution_coordinator.py` | ⚠ duplicate → remove |

## ENGINE FRAMEWORK (legacy `engines/`)

| Module | Canonical | Deprecated | Owner | Bootstrap | Used By | Migration |
|--------|-----------|------------|-------|-----------|---------|-----------|
| `engines/engine_contract.py` | ✅ `layer15_governance/engine_contract.py` | ⚠ | governance | — | governance | ✅ migrated |
| `engines/engine_registry.py` | ✅ `layer15_governance/engine_registry.py` | ⚠ | governance | — | governance | ✅ migrated |
| `engines/dependency_graph.py` | ✅ `layer15_governance/dependency_graph.py` | ⚠ | governance | — | governance | ✅ migrated |
| `engines/circuit_breaker.py` | 🎯 `layer23_monitoring/circuit_breaker.py` | ⚠ (now live) | monitoring | — | tbd | 🆕 migrate (B3) |
| `engines/health.py` | 🎯 `layer23_monitoring/engine_health.py` | ⚠ (now live) | monitoring | — | tbd | 🆕 migrate (B3) |
| `engines/metrics.py` | 🎯 `layer23_monitoring/engine_metrics.py` | ⚠ (now live) | monitoring | — | tbd | 🆕 migrate (B3) |
| `engines/engine_context.py` | 🎯 `shared/engine_context.py` | ⚠ | shared | — | tbd | 🆕 migrate (B4) |
| `engines/adapters/` | 🎯 owning-layer adapters | ⚠ | per-layer | — | tbd | 🆕 migrate (B4) |

## LAYER ENGINES (canonical ownership)

| Engine | Canonical | Owner | Bootstrap | Used By | Migration |
|--------|-----------|-------|-----------|---------|-----------|
| StorageLifecycleManager | `layer0_system/storage_lifecycle_manager.py` | Layer 0 | `_bootstrap_layer0` | lifecycle | ✅ |
| MarketFeed / WebsocketManager | `layer1_market/market_feed.py` | Layer 1 | `_bootstrap_layer1` | market data | ✅ |
| OptionChainService | `layer1_market/option_chain_service.py` | Layer 1 | `_bootstrap_layer1` | option chain | ✅ |
| DynamicSubscriptionManager | `layer1_market/subscription_manager.py` | Layer 1 | `_bootstrap_layer1` | market feed | ✅ |
| RuntimeManager | `layer2_runtime/runtime_manager.py` | Layer 2 | `_bootstrap_layer2` | runtime | ✅ |
| Heartbeat | `layer2_runtime/heartbeat.py` | Layer 2 | `_bootstrap_layer2` | runtime | ✅ |
| ServiceMonitor | `layer2_runtime/service_monitor.py` | Layer 2 | `_bootstrap_layer2` | runtime | ✅ |
| OptionChainManager | `layer3_optionchain/option_chain_manager.py` | Layer 3 | `_bootstrap_layer3` | option chain | ✅ |
| FeatureEngine / FeatureEngineeringService | `layer4_features/feature_engine.py`, `feature_service.py` | Layer 4 | `_bootstrap_layer4` | features | ✅ |
| ScannerManager / ScannerRuntime | `layer5_scanners/scanner_manager.py`, `scanner_runtime.py` | Layer 5 | `_wire_layer5_pipeline` | pipeline | ✅ |
| ProbabilityEngine / ProbabilityManager | `layer6_probability/probability_engine.py`, `probability_manager.py` | Layer 6 | `_wire_layer5_pipeline` | pipeline | ✅ |
| SignalEngine / SignalManager | `layer7_signals/signal_engine.py`, `signal_manager.py` | Layer 7 | `_wire_layer5_pipeline` | pipeline | ✅ |
| RiskEngine / RiskManager | `layer8_risk/risk_engine.py`, `risk_manager.py` | Layer 8 | `_wire_layer5_pipeline` | pipeline | ✅ |
| ExecutionEngine / ExecutionManager | `layer9_execution/execution_engine.py`, `execution_manager.py` | Layer 9 | `_bootstrap_layer9` + wiring | pipeline | ✅ |
| OutcomeManager | `layer10_outcomes/outcome_manager.py` | Layer 10 | `_bootstrap_layer10` | outcomes | ✅ |
| AnalyticsManager | `layer11_analytics/analytics_manager.py` | Layer 11 | `_bootstrap_layer11` | analytics | ✅ |
| PatternManager | `layer12_patterns/pattern_manager.py` | Layer 12 | `_bootstrap_layer12` | patterns | ✅ |
| PatternLibrary / LibraryRegistry | `layer13_library/pattern_library.py`, `library_registry.py` | Layer 13 | `_bootstrap_layer13` | library | ✅ |
| LearningManager | `layer14_learning/learning_manager.py` | Layer 14 | `_bootstrap_layer14` | learning | ✅ |
| GovernanceManager | `layer15_governance/governance_manager.py` | Layer 15 | `_bootstrap_layer15` | governance | ✅ |
| ExplanationManager | `layer16_explainability/explanation_manager.py` | Layer 16 | `_bootstrap_layer16` | explainability | ✅ |
| StrategyManager | `layer17_strategy/strategy_manager.py` | Layer 17 | `_bootstrap_layer17` | strategy | ✅ |
| PortfolioManager | `layer18_portfolio/portfolio_manager.py` | Layer 18 | `_bootstrap_layer18` | portfolio | ✅ |
| CapitalManager | `layer19_capital/capital_manager.py` | Layer 19 | `_bootstrap_layer19` (deferred start) | capital | ✅ |
| MarketMemoryManager | `layer20_market_memory/market_memory_manager.py` | Layer 20 | `_bootstrap_layer20` (deferred start) | memory | ✅ |
| ResearchManager | `layer21_research/research_manager.py` | Layer 21 | `_bootstrap_layer21` (deferred start) | research | ✅ |
| PromotionManager / PromotionRuntime | `layer22_promotion/promotion_manager.py`, `promotion_runtime.py` | Layer 22 | `_bootstrap_layer22` (started) | promotion | ✅ |
| MonitoringEngine / MonitoringManager / MonitoringRuntime | `layer23_monitoring/monitoring_engine.py`, `monitoring_manager.py`, `monitoring_runtime.py` | Layer 23 | `_bootstrap_layer23` (started) | monitoring | ✅ |

## SERVICES / READ-MODELS

| Service | Canonical | Owner | Bootstrap | Used By | Migration |
|---------|-----------|-------|-----------|---------|-----------|
| Portfolio read-model | `services/portfolio_service.py` | services | lifespan `portfolio_service.start()` | `/api/v2` portfolio | ✅ |
| Dashboard header | `services/dashboard_header_service.py` | services | lifespan `start()` | `/dashboard/header` | ✅ |
| Opportunities | `services/opportunities_service.py` | services | lifespan `start()` | `/api/v1/opportunities` | ✅ |
| Market Intelligence | `services/market_intelligence_service.py` | services | lifespan `start()` | `/api/v1/market-intelligence` | ✅ |
| Learning | `services/learning_service.py` | services | lifespan `start()` (skipped LIVE) | `/api/v2` learning | ✅ |
| Underlying registry | `core/underlying_registry.py` | core | import | feature/optionchain | ✅ |

## STORAGE / REPOSITORIES

| Repository | Canonical | Owner | Migration |
|-----------|-----------|-------|-----------|
| prediction / outcome / capital / analytics / pattern / learning / governance / explanation / strategy / portfolio / market_memory / research / monitoring / order | `storage/*_repository.py` | storage | ✅ |
| Feature store | `data/feature_store.py` + `layer4_features/feature_service.py` (tables) | data / Layer 4 | ✅ |

## GOVERNANCE / SEED

| Item | Canonical | Owner | Migration |
|------|-----------|-------|-----------|
| Validators | `governance/validators/*` | governance | ✅ |
| Seed fixtures (events, engines, features, decisions, formulas, projections, apis, dependencies) | `governance/fixtures/*.json` | governance | ✅ |

## FRONTEND

| Component | Canonical | Owner | Migration |
|-----------|-----------|-------|-----------|
| Dashboard page | `frontend/src/pages/Dashboard/DashboardPage.tsx` | frontend | ✅ single impl |
| Dashboard provider | `frontend/src/Dashboard/providers/DashboardDataProvider.tsx` | frontend | ✅ |
| Dashboard hook | `frontend/src/Dashboard/hooks/useDashboard.ts` | frontend | ✅ |
| Shared provider | `frontend/src/shared/providers/DashboardProvider.tsx` | frontend | ✅ |

## ROOT DEBUG / TMP / FIX SCRIPTS

| Category | Location | Status | Action |
|----------|----------|--------|--------|
| `debug_*.py`, `diag_*.py`, `fix*.py`, `tmp_*.py`, `patch_*.py`, `cert_probe*.py`, `verify_*_wiring.py`, `inspect_*.py`, `test_stage*_*.py`, `refine_dashboard_ui.py`, `fix2_sector_rotation.py`, `validate_adaptive_ai.py` | root | ⚠ duplicate-symbol source | Quarantine to `debug_archive/` (Phase C) |
| `.bak` / `.diag.bak` | `backend_v2/layer1_market/market_state.py.bak`, `market_feed.py.diag.bak`, `layer2_runtime/scheduler_runtime.py.bak` | ⚠ dead files | Remove (Phase C) |

---

## Verification Commands

- Scheduler importers: `grep -rn "engines.scheduler\|engines import scheduler" backend_v2`
- Coordinator importers: `grep -rn "engines.execution_coordinator" backend_v2`
- Engines importers: `grep -rn "from backend_v2.engines" backend_v2`
- get_execution_manager: `grep -n "def get_execution_manager" backend_v2/core/dependencies.py`
- venv exclusion for future analysis: add `venv/` to the ignore list in `scripts/repo_stabilization_analysis.py`.

---

## Change Control

- This map is authoritative. Any new module must be added here with Canonical/Deprecated/Owner/Bootstrap/Used By/Migration before merging.
- Deprecating a module requires marking it `⚠` and scheduling removal in `TODO_STABILIZATION.md`.
- Removing a deprecated module requires verifying zero importers (grep above) and updating both this map and `docs/ARCHITECTURE_BASELINE.md` in the same commit.

*End of MASTER CANONICAL MAP. Cross-reference: `docs/ARCHITECTURE_BASELINE.md` (the law), `TODO_STABILIZATION.md` (the backlog), `reports/stabilization_consolidation.md` (the evidence).*
