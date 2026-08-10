# Architecture Baseline (FROZEN)

**Status:** 🧊 FROZEN — This document is the authoritative, verified architecture of `algo_trading_v2`. From the freeze date forward, it is the single point of truth for canonical modules, ownership, lifecycle, and runtime behavior. Architecture disputes are resolved against this document.

**Freeze basis:** Completed Architecture Discovery Phase — repository audit, dependency audit, ownership audit, runtime audit, lifecycle audit, event-flow audit, and implementation backlog (`reports/stabilization_consolidation.md`, `TODO_STABILIZATION.md`).

**Investigation rule:** No further repository-wide audits are required. Investigation is complete (~95–98% of architecture is verified fact). Work pivots to implementation.

---

## 1. Canonical Boot (Startup Path)

```
root launch.py                    # thin compatibility wrapper
   └─ backend_v2.launch.main()    # THE single supported entrypoint
        └─ create_app()           # application.py — app factory + lifespan
             └─ uvicorn.Server.run()
```

- **Canonical launcher:** `backend_v2/launch.py` (`main()`).
- **App factory + lifespan:** `backend_v2/core/application.py` (`create_app()`).
- **Lifecycle orchestration:** `backend_v2/core/lifecycle.py` (`LifecycleManager.bootstrap()`).
- **Orderly stop coordinator:** `backend_v2/core/application_lifecycle.py` (`app_lifecycle`).
- **Root `launch.py`** is a compatibility wrapper (only `from backend_v2.launch import main; main()`).
- **Deprecated entrypoints (to archive):** root `restart_backend.py`, `restart_server.py`, `live_event_loop.py`, `execution_engine.py`. They do not create a second production path.

## 2. Canonical DI

- **Container:** `backend_v2/core/dependency_container.py` (`DependencyContainer`) — thread-safe singleton sharing `_shared_instances`.
- **Registry:** `backend_v2/core/registry.py` (`ServiceRegistry`) — thread-safe singleton sharing `_shared_services`.
- **Provider hub:** `backend_v2/core/dependencies.py` — `get_*` resolvers wired to the container.
- **Wiring point:** `LifecycleManager.bootstrap()` registers every layer service into both container and registry.
- **Known defect:** `core/dependencies.py` has a duplicate `get_execution_manager` definition (last wins; first is dead code). **Remove the BEFORE copy (P0).**

## 3. Canonical Event Bus

- **Transport (canonical runtime bus):** `backend_v2/core/event_bus.py` module-level `event_bus = EventBus()`. Single instance, registered as `"event_bus"` (Layer 1). All layer subscriptions ride this bus.
- **Enterprise facade (additive wrapper):** `backend_v2/eventbus/` — envelopes, store, DLQ, retry, ordering, idempotency, contract validation. It **wraps** (`get_enterprise_event_bus()`) the legacy bus; it does **not** replace or duplicate it.
- **Legacy bus is NOT deprecated for runtime** — it is the runtime transport. The enterprise facade is the hardening layer.

## 4. Canonical Scheduler

- **Canonical:** `backend_v2/layer2_runtime/scheduler.py` — `Scheduler`, `ScheduledEngine`. Created once in `_bootstrap_layer2`, registered as `"scheduler"`.
- **Deprecated:** `backend_v2/engines/scheduler.py` — NOT used by any bootstrap path. **Remove when importers verified (P0→P1).**
- Companion: `layer2_runtime/scheduler_runtime.py` (`SchedulerRuntime`, registers jobs).

## 5. Canonical Execution Coordinator

- **Canonical:** `backend_v2/layer2_runtime/execution_coordinator.py`.
- **Wired via:** `core/dependencies.py get_execution_coordinator()` → `layer2_runtime`.
- **Deprecated:** `backend_v2/engines/execution_coordinator.py` — orphaned (only `tests/engines/test_execution_coordinator.py` references it). **Remove when verified (P0→P1).**

## 6. Canonical Ownership & Layer Map

Each layer owns its manager / engine / runtime / registry. Layer 5 also wires downstream runtimes.

| Layer | Manager | Engine | Runtime | Canonical Module |
|-------|---------|--------|---------|------------------|
| 0 System | — | — | `StorageLifecycleManager` | `layer0_system/storage_lifecycle_manager.py` |
| 1 Market | `DynamicSubscriptionManager`, `WebsocketManager` | `MarketFeed`, `OptionChainService` | `MarketSnapshotService`, `MarketStatusService` | `layer1_market/*`, `core/event_bus.py` |
| 2 Runtime | `RuntimeManager`, `Scheduler`, `Heartbeat`, `ServiceMonitor` | `SchedulerRuntime` | `Startup/ShutdownPipeline` | `layer2_runtime/*` |
| 3 Option Chain | `OptionChainManager` | `ChainBuilder`, `GreeksEngine`, `IvEngine`, `PcrEngine`, `MaxPainEngine`, `OiBuildupEngine` | `IntradayAnalyticsRuntime`, `InsightsRuntime` | `layer3_optionchain/*` |
| 4 Features | `feature_manager` | `FeatureEngine`, `FeatureEngineeringService` | — | `layer4_features/*` |
| 5 Scanners | `ScannerManager` | `ScannerRegistry`, `CandidateRanker`, `ScannerEnhancer` | `ScannerRuntime` | `layer5_scanners/*` |
| 6 Probability | `ProbabilityManager` | `ProbabilityEngine`, `ProbabilityRegistry`, `ScoringEngine`, `ConfidenceEngine` | `ProbabilityRuntime` | `layer6_probability/*` |
| 7 Signals | `SignalManager` | `SignalEngine`, `SignalRegistry`, `EntrySignal`, `ExitSignal`, `RiskFilter`, `ConfirmationEngine` | `SignalRuntime` | `layer7_signals/*` |
| 8 Risk | `RiskManager` | `RiskEngine`, `CapitalManager`, `PositionSizer`, `StopLossEngine`, `RiskValidator` | `RiskRuntime` | `layer8_risk/*` |
| 9 Execution | `ExecutionManager` | `ExecutionEngine`, `OrderBuilder`, `OrderValidator`, `BrokerRouter`, `SlippageEngine`, `ExecutionMonitor` | `ExecutionRuntime` | `layer9_execution/*` |
| 10 Outcomes | `OutcomeManager` | `OutcomeEvaluator`, `OutcomeTracker`, `PredictionTracker`, `PredictionLifecycleManager`, `LearningDatasetBuilder` | — | `layer10_outcomes/*` |
| 11 Analytics | `AnalyticsManager` | `AccuracyEngine`, `CalibrationEngine`, `ScannerMetrics`, `StatisticsEngine` | — | `layer11_analytics/*` |
| 12 Patterns | `PatternManager` | `PatternDiscovery`, `PatternRegistry`, `FeatureImportance`, `MarketBehavior` | — | `layer12_patterns/*` |
| 13 Library | `LibraryRegistry` | `PatternLibrary`, `PatternVersioning` | — | `layer13_library/*` |
| 14 Learning | `LearningManager` | `AdaptiveLearning`, `ThresholdOptimizer`, `WeightOptimizer`, `ModelVersionManager` | — | `layer14_learning/*` |
| 15 Governance | `GovernanceManager` | `ApprovalEngine`, `AuditTracker`, `RollbackManager`, `ModelRegistry` | — | `layer15_governance/*` |
| 16 Explainability | `ExplanationManager` | `ExplainabilityEngine`, `FeatureAttribution`, `ConfidenceExplainer`, `PredictionTrace`, `DecisionSummary` | — | `layer16_explainability/*` |
| 17 Strategy | `StrategyManager` | `StrategyEngine`, `StrategySelector`, `StrategyWeights`, `StrategyValidator` | — | `layer17_strategy/*` |
| 18 Portfolio | `PortfolioManager` | `PortfolioEngine`, `CorrelationEngine`, `ExposureEngine`, `SectorRiskEngine`, `IndexRiskEngine`, `HedgeRecommender` | — | `layer18_portfolio/*` |
| 19 Capital | `CapitalManager` | `CapitalEngine`, `KellyOptimizer`, `OpportunityAllocator`, `ScannerBudget`, `CapitalValidator` | deferred start | `layer19_capital/*` |
| 20 Market Memory | `MarketMemoryManager` | `MarketMemoryEngine`, `MarketMemoryValidator` | deferred start | `layer20_market_memory/*` |
| 21 Research | `ResearchManager` | `ResearchEngine` | deferred start | `layer21_research/*` |
| 22 Promotion | `PromotionManager` | `PromotionEngine`, `CanaryEvaluator`, `PromotionValidator` | `PromotionRuntime` (started) | `layer22_promotion/*` |
| 23 Monitoring | `MonitoringManager` | `MonitoringEngine` | `MonitoringRuntime` (started) | `layer23_monitoring/*` |

## 7. Canonical Runtime Behavior

- **Bootstrap** bootstraps Layers 0→23 in order. Layer 5 wire step then constructs ScannerManager and initializes Probability/Signal/Risk/Execution runtimes.
- **Singletons:** `LifecycleManager._bootstrapped/_bootstrap_complete` are class-level; container/registry are process-shared singletons. Wiring happens **once per process**.
- **Runtime-mode gating:** In LIVE_TRADING, backtest/replay runtimes and `learning_service.start()` are skipped. Broker readiness is non-fatal (AUTH_REQUIRED is a valid boot state).
- **Failure handling:** Any layer bootstrap failure triggers rollback of all initialized layers (`_rollback_layers`). Shutdown tears down Layer 23→0, then deferred runtimes, then clears registries.
- **Required services asserted at startup** (`backend_v2/launch.py:_validate_runtime`): `event_bus`, `scheduler`, `runtime_manager`, `service_monitor`, `prediction_repository`, `prediction_lifecycle_manager`, `shadow_report_generator`, `execution_engine`. Startup fails if any is missing.

## 8. Canonical Execution Path (Layer 0 → Layer 23)

Layer 0 (storage) → Layer 1 (market feed/event bus) → Layer 2 (runtime/scheduler) → Layer 3 (option chain analytics) → Layer 4 (features) → **Layer 5 (ScannerManager) wires** Layer 6 (probability) → Layer 7 (signals) → Layer 8 (risk) → Layer 9 (execution) → Layer 10 (outcomes) → Layer 11 (analytics) → Layer 12 (patterns) → Layer 13 (library) → Layer 14 (learning) → Layer 15 (governance) → Layer 16 (explainability) → Layer 17 (strategy) → Layer 18 (portfolio) → Layer 19 (capital) → Layer 20 (market memory) → Layer 21 (research) → Layer 22 (promotion) → Layer 23 (monitoring).

Read-models and services (portfolio, dashboard header, opportunities, market intelligence, learning) subscribe to runtime events and project them — they never compute (delegating to layer engines).

## 9. Canons Enforced From This Point

1. One launcher: `backend_v2/launch.py`.
2. One app factory/lifespan: `backend_v2/core/application.py`.
3. One lifecycle: `LifecycleManager.bootstrap()` in `layer2_runtime`/`core`.
4. One DI: `DependencyContainer` + `ServiceRegistry`.
5. One scheduler: `layer2_runtime/scheduler.py`.
6. One execution coordinator: `layer2_runtime/execution_coordinator.py`.
7. One runtime event bus: `core/event_bus.py EventBus`, hardened by the additive `eventbus/` enterprise facade.
8. One owner per module: layer-owned manager/engine/runtime.

## 10. Change Control

- Any change to canonical modules listed in §1–§8 requires an update to this document and `MASTER_CANONICAL_MAP.md` **in the same commit**.
- Adding a duplicate module is prohibited. Refer to `MASTER_CANONICAL_MAP.md` before creating any file.
- Deprecation is the transition state; removal happens only after importers are verified (matching `TODO_STABILIZATION.md` phases).

---

*End of Architecture Baseline. Companion canonical map: `MASTER_CANONICAL_MAP.md`. Implementation backlog: `TODO_STABILIZATION.md`.*
