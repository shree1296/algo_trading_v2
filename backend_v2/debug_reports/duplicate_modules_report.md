# Duplicate Modules Report: backend ↔ backend_v2

> **Generated:** 2026-07-21  
> **Scope:** All Python classes/modules under `backend/` and `backend_v2/`  
> **Classification:**
> - **A** — Legacy only (no backend_v2 equivalent)
> - **B** — backend_v2 only (no legacy equivalent)
> - **C** — Both exist, backend_v2 is newer/refactored
> - **D** — Both required (serve distinct purposes)

> **Policy:** No source code modifications. Report only.

---

## Summary

| Classification | Count |
|---|---|
| **A** — Legacy only | **38 modules** |
| **B** — backend_v2 only | **94 modules** |
| **C** — Both exist, v2 is newer | **39 modules** |
| **D** — Both required | **0 modules** |

---

## 1. Services

| # | Module | Legacy Location | backend_v2 Location | Class | Status |
|---|---|---|---|---|---|
| 1 | MarketRegimeService | `backend/ai/regime_service.py` | — | `MarketRegimeService` | **A** |
| 2 | FeatureEngineeringService | `backend/ai/feature_service.py` | `backend_v2/layer4_features/feature_service.py` | `FeatureEngineeringService` | **C** |
| 3 | AnalyticsService | — | `backend_v2/layer3_optionchain/analytics_service.py` | `AnalyticsService` | **B** |
| 4 | TraceIdService | — | `backend_v2/core/trace_id_service.py` | `TraceIdService` | **B** |
| 5 | BotLogService | — | `backend_v2/api/bot_log_service.py` | `BotLogService` | **B** |
| 6 | CurrentDecisionService | — | `backend_v2/core/current_decision_service.py` | `CurrentDecisionService` | **B** |
| 7 | InstrumentService | `backend/data/instrument_service.py` | `backend_v2/data/instrument_service.py` | `InstrumentService` | **C** |
| 8 | OptionChainService | `backend/data/option_chain_service.py` | `backend_v2/layer1_market/option_chain_service.py` | `OptionChainService` | **C** |
| 9 | MarketDataGateway | `backend/data/market_data_gateway.py` | — | `MarketDataGateway` | **A** |
| 10 | VIXProvider | `backend/market/vix_provider.py` | — | `VIXProvider` | **A** |

---

## 2. Managers

| # | Module | Legacy Location | backend_v2 Location | Class | Status |
|---|---|---|---|---|---|
| 1 | ScannerManager | `backend/data/scanner_orchestrator.py` / `backend/analytics/smart_scanner_v3.py` (ScannerOrchestrator / SmartScanner) | `backend_v2/layer5_scanners/scanner_manager.py` | `ScannerManager` | **C** |
| 2 | ScannerManager | — | `backend_v2/layer5_scanners/scanner_manager.py` | `ScannerManager` | **B** |
| 3 | SubscriptionManager | — | `backend_v2/layer1_market/subscription_manager.py` | `DynamicSubscriptionManager` | **B** |
| 4 | OptionChainManager | — | `backend_v2/layer3_optionchain/option_chain_manager.py` | `OptionChainManager` | **B** |
| 5 | FeatureManager | — | `backend_v2/layer4_features/feature_manager.py` | `FeatureManager` | **B** |
| 6 | ProbabilityManager | — | `backend_v2/layer6_probability/probability_manager.py` | `ProbabilityManager` | **B** |
| 7 | SignalManager | — | `backend_v2/layer7_signals/signal_manager.py` | `SignalManager` | **B** |
| 8 | RiskManager | — | `backend_v2/layer8_risk/risk_manager.py` | `RiskManager` | **B** |
| 9 | ExecutionManager | — | `backend_v2/layer9_execution/execution_manager.py` | `ExecutionManager` | **B** |
| 10 | OutcomeManager | — | `backend_v2/layer10_outcomes/outcome_manager.py` | `OutcomeManager` | **B** |
| 11 | AnalyticsManager | — | `backend_v2/layer11_analytics/analytics_manager.py` | `AnalyticsManager` | **B** |
| 12 | PatternManager | — | `backend_v2/layer12_patterns/pattern_manager.py` | `PatternManager` | **B** |
| 13 | LibraryManager | — | `backend_v2/layer13_library/library_manager.py` | `LibraryManager` | **B** |
| 14 | LearningManager | — | `backend_v2/layer14_learning/learning_manager.py` | `LearningManager` | **B** |
| 15 | GovernanceManager | — | `backend_v2/layer15_governance/governance_manager.py` | `GovernanceManager` | **B** |
| 16 | ExplanationManager | — | `backend_v2/layer16_explainability/explanation_manager.py` | `ExplanationManager` | **B** |
| 17 | StrategyManager | — | `backend_v2/layer17_strategy/strategy_manager.py` | `StrategyManager` | **B** |
| 18 | PortfolioManager | — | `backend_v2/layer18_portfolio/portfolio_manager.py` | `PortfolioManager` | **B** |
| 19 | CapitalManager | `backend/strategy/portfolio_manager.py` (StrategyPortfolioManager) | `backend_v2/layer19_capital/capital_manager.py` | `CapitalManager` | **C** |
| 20 | CapitalManager | — | `backend_v2/layer8_risk/capital_manager.py` | `CapitalManager` | **B** |
| 21 | MarketMemoryManager | — | `backend_v2/layer20_market_memory/market_memory_manager.py` | `MarketMemoryManager` | **B** |
| 22 | ResearchManager | — | `backend_v2/layer21_research/research_manager.py` | `ResearchManager` | **B** |
| 23 | PromotionManager | — | `backend_v2/layer22_promotion/promotion_manager.py` | `PromotionManager` | **B** |
| 24 | MonitoringManager | — | `backend_v2/layer23_monitoring/monitoring_manager.py` | `MonitoringManager` | **B** |
| 25 | RuntimeManager | — | `backend_v2/layer2_runtime/runtime_manager.py` | `RuntimeManager` | **B** |
| 26 | StorageLifecycleManager | — | `backend_v2/layer0_system/storage_lifecycle_manager.py` | `StorageLifecycleManager` | **B** |
| 27 | MarketSnapshotManager | `backend/broker/market_snapshot_manager.py` | — | `MarketSnapshotManager` | **A** |
| 28 | TradeCandidateAggregator | `backend/data/trade_candidate_aggregator.py` | — | `TradeCandidateAggregator` | **A** |
| 29 | BracketOrderManager | `backend/strategy/bracket_order_manager.py` | — | `BracketOrderManager` | **A** |
| 30 | OrderReconciler | `backend/strategy/organization_reconciler.py` | — | `OrderReconciler` | **A** |
| 31 | LifecycleManager | — | `backend_v2/core/lifecycle.py` | `LifecycleManager` | **B** |
| 32 | ApplicationLifecycle | `backend/core/application_lifecycle.py` | — | `ApplicationLifecycle` | **A** |

---

## 3. Engines

| # | Module | Legacy Location | backend_v2 Location | Class | Status |
|---|---|---|---|---|---|
| 1 | ProbabilityEngine | `backend/ai/probability_engine.py` | `backend_v2/layer6_probability/probability_engine.py` | `ProbabilityEngine` | **C** |
| 2 | FeatureEngine | `backend/ai/feature_engine.py` | `backend_v2/layer4_features/feature_engine.py` | `FeatureEngine` | **C** |
| 3 | SignalEngine | `backend/analytics/signal_engine.py` / `backend/analytics/signal_engine_v7.py` | `backend_v2/layer7_signals/signal_engine.py` | `SignalEngine` | **C** |
| 4 | RiskEngine | `backend/risk/risk_engine.py` | `backend_v2/layer8_risk/risk_engine.py` | `RiskEngine` | **C** |
| 5 | ExecutionEngine | `backend/risk/execution_engine.py` | `backend_v2/layer9_execution/execution_engine.py` | `ExecutionEngine` | **C** |
| 6 | PerformanceEngine | `backend/analytics/performance_engine.py` | `backend_v2/layer11_analytics/performance_engine.py` | `PerformanceEngine` | **C** |
| 7 | PatternDiscovery | `backend/patterns/pattern_discovery.py` | `backend_v2/layer12_patterns/pattern_discovery.py` | `PatternDiscovery` | **C** |
| 8 | GreeksEngine | `backend/analytics/greeks_engine.py` | `backend_v2/layer3_optionchain/greeks_engine.py` | `GreeksEngine` | **C** |
| 9 | MaxPainEngine | `backend/analytics/max_pain_engine.py` | `backend_v2/layer3_optionchain/max_pain_engine.py` | `MaxPainEngine` | **C** |
| 10 | VolatilityEngine | `backend/analytics/volatility_engine.py` | — | `VolatilityEngine` | **A** |
| 11 | TrendEngine | `backend/analytics/trend_engine.py` | — | `TrendEngine` | **A** |
| 12 | MarketStructureEngine | `backend/analytics/market_structure_engine.py` | — | `MarketStructureEngine` | **A** |
| 13 | MomentumBurstEngine | `backend/analytics/momentum_burst_engine.py` | — | `MomentumBurstEngine` | **A** |
| 14 | MeanReversionEngine | `backend/analytics/mean_reversion_engine.py` | — | `MeanReversionEngine` | **A** |
| 15 | GammaSqueezeEngine | `backend/analytics/gamma_squeeze_engine.py` | — | `GammaSqueezeEngine` | **A** |
| 16 | ExpiryEngine | `backend/analytics/expiry_engine.py` | — (replaced by ExpiryManager) | `ExpiryEngine` | **A** |
| 17 | AnomalyEngine | `backend/analytics/anomaly_engine.py` | — | `AnomalyEngine` | **A** |
| 18 | RegimeDetectionEngine | `backend/ai/regime_engine.py` | — | `RegimeDetectionEngine` | **A** |
| 19 | ConfirmationEngine | — | `backend_v2/layer7_signals/confirmation_engine.py` | `ConfirmationEngine` | **B** |
| 20 | ConfidenceEngine | — | `backend_v2/layer6_probability/confidence_engine.py` | `ConfidenceEngine` | **B** |
| 21 | CalibrationEngine | — | `backend_v2/layer11_analytics/calibration_engine.py` | `CalibrationEngine` | **B** |
| 22 | AccuracyEngine | — | `backend_v2/layer11_analytics/accuracy_engine.py` | `AccuracyEngine` | **B** |
| 23 | CorrelationEngine | — | `backend_v2/layer18_portfolio/correlation_engine.py` | `CorrelationEngine` | **B** |
| 24 | ExposureEngine | — | `backend_v2/layer18_portfolio/exposure_engine.py` | `ExposureEngine` | **B** |
| 25 | SectorRiskEngine | — | `backend_v2/layer18_portfolio/sector_risk_engine.py` | `SectorRiskEngine` | **B** |
| 26 | IndexRiskEngine | — | `backend_v2/layer18_portfolio/index_risk_engine.py` | `IndexRiskEngine` | **B** |
| 27 | CapitalEngine | — | `backend_v2/layer19_capital/capital_engine.py` | `CapitalEngine` | **B** |
| 28 | MarketMemoryEngine | — | `backend_v2/layer20_market_memory/market_memory_engine.py` | `MarketMemoryEngine` | **B** |
| 29 | ResearchEngine | — | `backend_v2/layer21_research/research_engine.py` | `ResearchEngine` | **B** |
| 30 | PromotionEngine | — | `backend_v2/layer22_promotion/promotion_engine.py` | `PromotionEngine` | **B** |
| 31 | MonitoringEngine | — | `backend_v2/layer23_monitoring/monitoring_engine.py` | `MonitoringEngine` | **B** |
| 32 | StrategyEngine | — | `backend_v2/layer17_strategy/strategy_engine.py` | `StrategyEngine` | **B** |
| 33 | ExplainabilityEngine | — | `backend_v2/layer16_explainability/explainability_engine.py` | `ExplainabilityEngine` | **B** |
| 34 | SlippageEngine | — | `backend_v2/layer9_execution/slippage_engine.py` | `SlippageEngine` | **B** |
| 35 | StopLossEngine | — | `backend_v2/layer8_risk/stoploss_engine.py` | `StopLossEngine` | **B** |
| 36 | ApprovalEngine | — | `backend_v2/layer15_governance/approval_engine.py` | `ApprovalEngine` | **B** |
| 37 | CompositeScoringService | `backend/ai/composite_engine.py` | — | `CompositeScoringService` | **A** |
| 38 | ImprovementEngine | `backend/ai/improvement_engine.py` | — | `ImprovementEngine` | **A** |
| 39 | MarketDataHealthEngine | `backend/ai/market_data_health.py` | — | `MarketDataHealthEngine` | **A** |
| 40 | MetaAIEngine | `backend/storage/meta_ai_engine.py` | — | `MetaAIEngine` | **A** |
| 41 | FailureLibraryEngine | `backend/ai/failure_library.py` | — | `FailureLibraryEngine` | **A** |
| 42 | LearningEngine | `backend/ai/learning_engine.py` | — | `LearningEngine` | **A** |
| 43 | AnomalyEngine | `backend/analytics/anomaly_engine.py` | — | `AnomalyEngine` | **A** |
| 44 | PCR Engine | `backend/analytics/pcr_engine.py` | `backend_v2/layer3_optionchain/pcr_engine.py` | `PcrEngine` | **C** |
| 45 | OiBuildupEngine | `backend/analytics/oi_build_up_engine.py` | `backend_v2/layer3_optionchain/oi_buildup_engine.py` | `OiBuildupEngine` | **C** |
| 46 | IV Engine | `backend/storage/meta_ai_engine.py` (partial) | `backend_v2/layer3_optionchain/iv_engine.py` | `IvEngine` | **B** |
| 47 | BenchmarkEngine | — | `backend_v2/layer21_research/benchmark_engine.py` | `BenchmarkEngine` | **B** |
| 48 | LearningEngine (Phase9) | `backend/ai/learning_engine_phase9.py` | — | `LearningEnginePhase9` | **A** |

---

## 4. Repositories / Storage

| # | Module | Legacy Location | backend_v2 Location | Class | Status |
|---|---|---|---|---|---|
| 1 | PredictionRepository | `backend/storage/prediction_repository.py` | `backend_v2/storage/prediction_repository.py` | `PredictionRepository` | **C** |
| 2 | PatternRepository | — | `backend_v2/storage/pattern_repository.py` | `PatternRepository` | **B** |
| 3 | AnalyticsRepository | — | `backend_v2/storage/analytics_repository.py` | `AnalyticsRepository` | **B** |
| 4 | OutcomeRepository | — | `backend_v2/storage/outcome_repository.py` | `OutcomeRepository` | **B** |
| 5 | CapitalRepository | — | `backend_v2/storage/capital_repository.py` | `CapitalRepository` | **B** |
| 6 | GovernanceRepository | — | `backend_v2/storage/governance_repository.py` | `GovernanceRepository` | **B** |
| 7 | LearningRepository | — | `backend_v2/storage/learning_repository.py` | `LearningRepository` | **B** |
| 8 | MarketMemoryRepository | — | `backend_v2/storage/market_memory_repository.py` | `MarketMemoryRepository` | **B** |
| 9 | MonitoringRepository | — | `backend_v2/storage/monitoring_repository.py` | `MonitoringRepository` | **B** |
| 10 | PortfolioRepository | — | `backend_v2/storage/portfolio_repository.py` | `PortfolioRepository` | **B** |
| 11 | StrategyRepository | — | `backend_v2/storage/strategy_repository.py` | `StrategyRepository` | **B** |
| 12 | ResearchRepository | — | `backend_v2/storage/research_repository.py` | `ResearchRepository` | **B** |
| 13 | ExplanationRepository | — | `backend_v2/storage/explanation_repository.py` | `ExplanationRepository` | **B** |
| 14 | ProductionRepository | — | `backend_v2/layer22_promotion/production_repository.py` | `ProductionRepository` | **B** |
| 15 | SignalStore | `backend/analytics/signal_store.py` | — | `SignalStore` | **A** |
| 16 | PredictionDB | `backend/ai/prediction_db.py` | — | `PredictionDB` (legacy) | **A** |
| 17 | PredictionRepository | `backend/storage/prediction_repository.py` | `backend_v2/storage/prediction_repository.py` | `PredictionRepository` | **C** |
| 18 | MarketStateStore | `backend/analytics/market_state_store.py` | `backend_v2/layer4_features/market_state_store.py` | `MarketStateStore` | **C** |

---

## 5. Validators

| # | Module | Legacy Location | backend_v2 Location | Class | Status |
|---|---|---|---|---|---|
| 1 | BrokerValidator | — | `backend_v2/layer0/broker_validator.py` | `BrokerValidator` | **B** |
| 2 | ConfigurationValidator | — | `backend_v2/layer0/configuration_validator.py` | `ConfigurationValidator` | **B** |
| 3 | InfrastructureValidator | — | `backend_v2/layer0/infrastructure_validator.py` | `InfrastructureValidator` | **B** |
| 4 | StartupValidator | — | `backend_v2/layer0/startup_validator.py` | `StartupValidator` | **B** |
| 5 | OrderValidator | — | `backend_v2/layer9_execution/order_validator.py` | `OrderValidator` | **B** |
| 6 | ChainValidator | — | `backend_v2/layer3_optionchain/chain_validator.py` | `ChainValidator` | **B** |
| 7 | PortfolioValidator | — | `backend_v2/layer18_portfolio/portfolio_validator.py` | `PortfolioValidator` | **B** |
| 8 | CapitalValidator | — | `backend_v2/layer19_capital/capital_validator.py` | `CapitalValidator` | **B** |
| 9 | RiskValidator | — | `backend_v2/layer8_risk/risk_validator.py` | `RiskValidator` | **B** |
| 10 | StrategyValidator | — | `backend_v2/layer17_strategy/strategy_validator.py` | `StrategyValidator` | **B** |
| 11 | MarketMemoryValidator | — | `backend_v2/layer20_market_memory/market_memory_validator.py` | `MarketMemoryValidator` | **B** |
| 12 | ResearchValidator | — | `backend_v2/layer21_research/research_validator.py` | `ResearchValidator` | **B** |
| 13 | PromotionValidator | — | `backend_v2/layer22_promotion/promotion_validator.py` | `PromotionValidator` | **B** |
| 14 | HealthManager | — | `backend_v2/layer0/health_manager.py` | `HealthManager` | **B** |
| 15 | SimulatorValidator | `backend/api/routes/simulator_validator.py` | — | `SimulatorValidator` | **A** |
| 16 | Phase4StructureGate | `backend/analytics/phase4_structure_gate.py` | — | `Phase4StructureGate` | **A** |

---

## 6. Utilities / Core

| # | Module | Legacy Location | backend_v2 Location | Class | Status |
|---|---|---|---|---|---|
| 1 | EventBus | `backend/event_bus.py` | `backend_v2/core/event_bus.py` | `EventBus` | **C** |
| 2 | TickNormalizer | `backend/core/tick_normalizer.py` | `backend_v2/layer1_market/tick_normalizer.py` | `TickNormalizer` | **C** (nearly identical code) |
| 3 | Settings | `backend/config/settings.py` | `backend_v2/config.py` | `Settings` | **C** |
| 4 | MarketState | — (raw dict-based) | `backend_v2/core/contracts/market_state.py` | `MarketState` | **B** |
| 5 | DependencyContainer | — | `backend_v2/core/dependency_container.py` | `DependencyContainer` | **B** |
| 6 | ServiceRegistry | — | `backend_v2/core/registry.py` | `ServiceRegistry` | **B** |
| 7 | EngineTraceRecorder | — | `backend_v2/core/engine_trace.py` | `EngineTraceRecorder` | **B** |
| 8 | TraceIdService | — | `backend_v2/core/trace_id_service.py` | `TraceIdService` | **B** |
| 9 | PipelineLogger | — | `backend_v2/core/pipeline_logger.py` | `PipelineLogger` | **B** |
| 10 | PerformanceTimer | — | `backend_v2/core/performance_timer.py` | `PerformanceTimer` | **B** |
| 11 | RejectionRules | — | `backend_v2/core/rejection_rules.py` | `RiskRule`, `SignalRule`, `AdaptiveRule` | **B** |
| 12 | Constants | — | `backend_v2/core/constants.py` | `LayerStatus` | **B** |
| 13 | BacktestUtility | `backend/analytics/backtest_utils.py` | — | `BacktestUtility` | **A** |
| 14 | StructuredLogger | `backend/analytics/logger.py` | — | `StructuredLogger` | **A** |

---

## 7. WebSocket / Market Feed

| # | Module | Legacy Location | backend_v2 Location | Class | Status |
|---|---|---|---|---|---|
| 1 | WebsocketManager | `backend/data/websocket_manager.py` | `backend_v2/layer1_market/market_feed.py` | `WebsocketManager` | **C** |
| 2 | ClientWebsocketManager | `backend/data/websocket_manager.py` | `backend_v2/layer1_market/websocket.py` | `ClientWebsocketManager` | **C** |
| 3 | DynamicSubscriptionManager | `backend/data/subscription_manager.py` | `backend_v2/layer1_market/subscription_manager.py` | `DynamicSubscriptionManager` | **C** |
| 4 | LegacyWebSocketCompatibilityAdapter | — | `backend_v2/api/websocket_compat.py` | `LegacyWebSocketCompatibilityAdapter` | **B** |

---

## 8. Broker / Auth Code

| # | Module | Legacy Location | backend_v2 Location | Class | Status |
|---|---|---|---|---|---|
| 1 | KiteClient | `backend/broker/zerodha/kite_client.py` | — | `KiteClient` | **A** |
| 2 | SessionManager | `backend/broker/zerodha/session_manager.py` | — | `SessionManager` | **A** |
| 3 | ZerodhaAuth | `backend/broker/zerodha/auth.py` | — | `ZerodhaAuth` | **A** |
| 4 | BrokerRouter | — | `backend_v2/layer9_execution/broker_router.py` | `BrokerRouter` | **B** |
| 5 | OrderRouter | `backend/api/routes/order_router.py` | `backend_v2/layer9_execution/order_router.py` | `OrderRouter` | **C** |
| 6 | _FallbackBrokerAuthService | — | `backend_v2/core/dependencies.py` | `_FallbackBrokerAuthService` | **B** |
| 7 | _FallbackBrokerSessionRepository | — | `backend_v2/core/dependencies.py` | `_FallbackBrokerSessionRepository` | **B** |
| 8 | MockMarketFeed | — | `backend_v2/mock_market/market_feed.py` | `MockMarketFeed` | **B** |

---

## 9. Analytics / Data Science

| # | Module | Legacy Location | backend_v2 Location | Class | Status |
|---|---|---|---|---|---|
| 1 | PredictionTracker | `backend/learning/prediction_tracker.py` | `backend_v2/layer10_outcomes/prediction_tracker.py` | `PredictionTracker` | **C** |
| 2 | PredictionLifecycleManager | `backend/learning/prediction_lifecycle_manager.py` | `backend_v2/layer10_outcomes/prediction_lifecycle_manager.py` | `PredictionLifecycleManager` | **C** |
| 3 | OutcomeTracker | `backend/learning/outcome_tracker.py` | `backend_v2/layer10_outcomes/outcome_tracker.py` | `OutcomeTracker` | **C** |
| 4 | OutcomeEvaluator | `backend/ai/outcome_evaluator.py` | `backend_v2/layer10_outcomes/outcome_evaluator.py` | `OutcomeEvaluator` | **C** |
| 5 | LearningDatasetBuilder | `backend/ai/learning_dataset_builder.py` | `backend_v2/layer10_outcomes/learning_dataset_builder.py` | `LearningDatasetBuilder` | **C** |
| 6 | ScannerMetrics | — | `backend_v2/layer11_analytics/scanner_metrics.py` | `ScannerMetrics` | **B** |
| 7 | StatisticsEngine | — | `backend_v2/layer11_analytics/statistics.py` | `StatisticsEngine` | **B** |
| 8 | AdaptiveWeightEngine | `backend/layer14/adaptive_weight_engine.py` | `backend_v2/layer14_learning/weight_optimizer.py` | `WeightOptimizer` | **C** |
| 9 | AdaptiveLearning | — | `backend_v2/layer14_learning/adaptive_learning.py` | `AdaptiveLearning` | **B** |
| 10 | PatternLibraryEngine | `backend/layer13/pattern_library.py` | `backend_v2/layer13_library/pattern_library.py` | `PatternLibrary` | **C** |
| 11 | PatternVersioning | `backend/layer13/pattern_versioning.py` | `backend_v2/layer13_library/pattern_versioning.py` | `PatternVersioning` | **C** |
| 12 | PatternRanker | `backend/layer13/pattern_ranker.py` | — | `PatternRanker` | **A** |
| 13 | PatternAging | `backend/layer13/pattern_aging.py` | — | `PatternAging` | **A** |
| 14 | PatternConfidenceTracker | `backend/layer13/pattern_confidence.py` | — | `PatternConfidenceTracker` | **A** |
| 15 | PatternPromoter | `backend/layer13/pattern_promoter.py` | — | `PatternPromoter` | **A** |
| 16 | PatternUsageTracker | `backend/layer13/pattern_usage_tracker.py` | — | `PatternUsageTracker` | **A** |
| 17 | PatternFeed | `backend/layer13/pattern_feed.py` | — | `PatternFeed` | **A** |
| 18 | PatternLibraryPublisher | `backend/layer13/pattern_publisher.py` | — | `PatternLibraryPublisher` | **A** |
| 19 | PredictionAccuracyEngine | `backend/learning/prediction_accuracy_engine.py` | — (replaced by AccuracyEngine) | `PredictionAccuracyEngine` | **A** |
| 20 | PerformanceAnalytics | `backend/learning/performance_analytics.py` | — (replaced by PerformanceEngine) | `PerformanceAnalytics` | **A** |
| 21 | SignalSmoother | `backend/analytics/signal_smoother.py` | — | `SignalSmoother` | **A** |
| 22 | SignalQualityScorer | `backend/analytics/signal_quality_scorer.py` | — | `SignalQualityScorer` | **A** |
| 23 | SignalPerformanceTracker | `backend/analytics/signal_performance_tracker.py` | — | `SignalPerformanceTracker` | **A** |
| 24 | SignalLifecycleManager | `backend/analytics/signal_lifecycle_manager.py` | — | `SignalLifecycleManager` | **A** |
| 25 | MarketSimulator | `backend/strategy/market_simulator.py` | — | `MarketSimulator` | **A** |
| 26 | AdaptiveAILayer | `backend/strategy/adaptive_ai.py` | — | `AdaptiveAILayer` | **A** |

---

## 10. API Routes

| # | Module | Legacy Location (backend/api/routes/) | backend_v2 Location | Status |
|---|---|---|---|---|
| 1 | OrderRouter | `order_router.py` | `layer9_execution/order_router.py` | **C** |
| 2 | PositionManager | `position_manager.py` | `layer9_execution/position_manager.py` | **C** |
| 3 | ExecutionEngine | `execution_engine.py` | `layer9_execution/execution_engine.py` | **C** |
| 4 | ScannerControl | `scanner_control.py` | `api/scanner_router.py` | **C** |
| 5 | ScannerStream | `scanner_stream.py` | (WebSocket in scanner_router) | **C** |
| 6 | OptionChainStream | `option_chain_stream.py` | `api/option_chain_router.py` | **C** |
| 7 | ZerodhaRoutes | `zerodha_routes.py` | `api/broker_router.py` | **C** |
| 8 | WebsocketRoutes | `websocket_routes.py` | `api/websocket_compat.py` | **C** |
| 9 | DebugRoutes | `debug.py`, `debug_routes.py` | `api/debug_router.py` | **C** |
| 10 | SignalRoutes | `signal_routes.py` | `api/signal_router.py` | **C** |
| 11 | BrainEngine | `brain_engine.py` | — | **A** |
| 12 | AdaptiveAI | `adaptive_ai.py` | — | **A** |
| 13 | ExecutionStream | `execution_stream.py` | — | **A** |
| 14 | PnLTracker | `pnl_tracker.py` | — | **A** |
| 15 | RiskGate | `risk_gate.py` | — | **A** |
| 16 | StreamProcessor | `stream_processor.py` | — | **A** |
| 17 | TrailingEngine | `trailing_engine.py` | — | **A** |
| 18 | MarketRoutes | `market_routes.py` | — | **A** |
| 19 | MarketStreamService | `market_stream_service.py` | — | **A** |
| 20 | InstrumentService | `instrument_service.py` | — | **A** |
| 21 | AiRoutes | `ai_routes.py` | — | **A** |
| 22 | MainDistributed | `main_distributed.py` | — | **A** |
| 23 | OiBuildUpEngine | `oi_build_up_engine.py` | (moved to layer3) | **C** |
| 24 | CompatRouter | — | `api/compat_router.py` | **B** |
| 25 | BrokerRouter | — | `api/broker_router.py` | **B** |
| 26 | BotLogRouter | — | `api/bot_log_router.py` | **B** |
| 27 | CurrentDecisionRouter | — | `api/current_decision_router.py` | **B** |
| 28 | DashboardRouter | — | `api/dashboard_router.py` | **B** |
| 29 | DashboardAnalyticsRouter | — | `api/dashboard_analytics_router.py` | **B** |
| 30 | DebugMetricsRouter | — | `api/debug_metrics_router.py` | **B** |
| 31 | MonitoringRouter | — | `api/monitoring_router.py` | **B** |
| 32 | OptionChainRouter | — | `api/option_chain_router.py` | **B** |
| 33 | PortfolioRouter | — | `api/portfolio_router.py` | **B** |
| 34 | ShadowDashboardRouter | — | `api/shadow_dashboard_router.py` | **B** |

---

## 11. Contracts / Models

| # | Module | Legacy Location | backend_v2 Location | Class | Status |
|---|---|---|---|---|---|
| 1 | ModelRegistry | `backend/models/registry.py` | `backend_v2/layer15_governance/model_registry.py` | `ModelRegistry` | **C** |
| 2 | Tick | — | `backend_v2/core/contracts/tick.py` | `Tick` | **B** |
| 3 | Signal | — | `backend_v2/core/contracts/signal.py` | `Signal` | **B** |
| 4 | FeatureVector | — | `backend_v2/core/contracts/feature_vector.py` | `FeatureVector` | **B** |
| 5 | OptionChain | — | `backend_v2/core/contracts/option_chain.py` | `OptionChain` | **B** |
| 6 | Prediction | — | `backend_v2/core/contracts/prediction.py` | `Prediction` | **B** |
| 7 | Regime | — | `backend_v2/core/contracts/regime.py` | `Regime` | **B** |
| 8 | Execution | — | `backend_v2/core/contracts/execution.py` | `Execution` | **B** |
| 9 | ScannerCandidate | `backend/analytics/base_scanner.py` | `backend_v2/core/contracts/scanner_candidate.py` | `ScannerCandidate` | **C** |
| 10 | MarketState | — | `backend_v2/core/contracts/market_state.py` | `MarketState` | **B** |
| 11 | MarketRegime (Enum) | `backend/strategy/market_regimes.py` | — | `MarketRegime` | **A** |

---

## 12. Duplicate API Endpoints

| # | Endpoint | Legacy Router | backend_v2 Router | Status |
|---|---|---|---|---|
| 1 | `/health` | (legacy main.py) | `backend_v2/core/application.py` | **C** |
| 2 | `/api/v1/system/health` | (legacy debug/health routes) | `backend_v2/api/compat_router.py` | **C** |
| 3 | `/api/v1/broker/profile` | `zerodha_routes.py` | `broker_router.py` | **C** |
| 4 | `/api/v1/zerodha/*` | `zerodha_routes.py` | `broker_router.py` | **C** |
| 5 | `/api/v1/positions` | `position_manager.py` | (via broker_router) | **C** |
| 6 | `/api/v1/holdings` | `position_manager.py` | (via broker_router) | **C** |
| 7 | `/api/v1/optionchain/*` | `option_chain_stream.py` | `option_chain_router.py` | **C** |
| 8 | `/api/v1/scanner/*` | `scanner_control.py` | `scanner_router.py` | **C** |
| 9 | `/api/v1/signals/*` | `signal_routes.py` | `signal_router.py` | **C** |
| 10 | `/api/v1/debug/*` | `debug.py`, `debug_routes.py` | `debug_router.py` | **C** |
| 11 | WebSocket endpoints | `websocket_routes.py` | `websocket_compat.py` | **C** |
| 12 | `/api/v2/*` (portfolio) | — | `portfolio_router.py` | **B** |
| 13 | `/api/v1/monitoring/*` | — | `monitoring_router.py` | **B** |
| 14 | `/api/v1/shadow/dashboard` | — | `shadow_dashboard_router.py` | **B** |
| 15 | `/api/v1/dashboard/*` | — | `dashboard_router.py` | **B** |
| 16 | `/api/v1/current-decision` | — | `current_decision_router.py` | **B** |
| 17 | `/ws/bot-log` | — | `bot_log_router.py` | **B** |
| 18 | `/market-stream` | — | `websocket_compat.py` | **B** |

---

## 13. Legacy-Only Modules (Classification A — Full List)

These modules exist ONLY in `backend/` with NO equivalent in `backend_v2/`. They are candidates for deletion if the legacy backend is removed.

| # | Legacy Module | Category |
|---|---|---|
| 1 | `backend/broker/zerodha/kite_client.py` — `KiteClient` | Broker |
| 2 | `backend/broker/zerodha/session_manager.py` — `SessionManager` | Broker |
| 3 | `backend/broker/zerodha/auth.py` — `ZerodhaAuth` | Broker |
| 4 | `backend/core/application_lifecycle.py` — `ApplicationLifecycle` | Core |
| 5 | `backend/market/market_calendar.py` — `MarketCalendar` | Market |
| 6 | `backend/market/market_session.py` — `MarketSession` | Market |
| 7 | `backend/market/vix_provider.py` — `VIXProvider` | Market |
| 8 | `backend/ai/regime_engine.py` — `RegimeDetectionEngine` | AI |
| 9 | `backend/ai/composite_engine.py` — `CompositeScoringService` | AI |
| 10 | `backend/ai/failure_library.py` — `FailureLibraryEngine` | AI |
| 11 | `backend/ai/improvement_engine.py` — `ImprovementEngine` | AI |
| 12 | `backend/ai/market_data_health.py` — `MarketDataHealthEngine` | AI |
| 13 | `backend/ai/learning_engine.py` — `LearningEngine` | AI |
| 14 | `backend/ai/learning_engine_phase9.py` — `LearningEnginePhase9` | AI |
| 15 | `backend/analytics/momentum_burst_engine.py` — `MomentumBurstEngine` | Analytics |
| 16 | `backend/analytics/mean_reversion_engine.py` — `MeanReversionEngine` | Analytics |
| 17 | `backend/analytics/gamma_squeeze_engine.py` — `GammaSqueezeEngine` | Analytics |
| 18 | `backend/analytics/expiry_engine.py` — `ExpiryEngine` | Analytics |
| 19 | `backend/analytics/anomaly_engine.py` — `AnomalyEngine` | Analytics |
| 20 | `backend/analytics/market_structure_engine.py` — `MarketStructureEngine` | Analytics |
| 21 | `backend/analytics/volatility_engine.py` — `VolatilityEngine` | Analytics |
| 22 | `backend/analytics/trend_engine.py` — `TrendEngine` | Analytics |
| 23 | `backend/analytics/execution_analytics.py` — `_ExecutionAnalyticsLegacy` | Analytics |
| 24 | `backend/analytics/execution_optimizer.py` — `_ExecutionOptimizerLegacy` | Analytics |
| 25 | `backend/analytics/execution_quality.py` — `_ExecutionQualityEngineLegacy` | Analytics |
| 26 | `backend/analytics/signal_store.py` — `SignalStore` | Analytics |
| 27 | `backend/analytics/signal_lifecycle_manager.py` — `SignalLifecycleManager` | Analytics |
| 28 | `backend/analytics/signal_performance_tracker.py` — `SignalPerformanceTracker` | Analytics |
| 29 | `backend/analytics/signal_quality_scorer.py` — `SignalQualityScorer` | Analytics |
| 30 | `backend/analytics/signal_smoother.py` — `SignalSmoother` | Analytics (moved/refactored) |
| 31 | `backend/layer13/pattern_ranker.py` — `PatternRanker` | Patterns |
| 32 | `backend/layer13/pattern_aging.py` — `PatternAging` | Patterns |
| 33 | `backend/layer13/pattern_confidence.py` — `PatternConfidenceTracker` | Patterns |
| 34 | `backend/layer13/pattern_promoter.py` — `PatternPromoter` | Patterns |
| 35 | `backend/layer13/pattern_usage_tracker.py` — `PatternUsageTracker` | Patterns |
| 36 | `backend/layer13/pattern_feed.py` — `PatternFeed` | Patterns |
| 37 | `backend/layer13/pattern_publisher.py` — `PatternLibraryPublisher` | Patterns |
| 38 | `backend/strategy/market_simulator.py` — `MarketSimulator` | Strategy |

---

## 14. backend_v2 Only Modules (Classification B — Full List)

These modules exist ONLY in `backend_v2/` with NO equivalent in `backend/`. These represent the new architecture.

| # | backend_v2 Module | Category |
|---|---|---|
| 1-13 | All **storage/\*.py** repositories (13 files) | Storage |
| 2 | `core/dependency_container.py`, `core/registry.py` | DI / Registry |
| 3 | `core/engine_trace.py`, `core/trace_id_service.py` | Observability |
| 4 | `core/current_decision_service.py` | Decision State |
| 5 | `core/pipeline_logger.py`, `core/performance_timer.py` | Pipeline |
| 6 | `core/constants.py`, `core/rejection_rules.py`, `core/exceptions.py` | Core |
| 7 | `api/bot_log_router.py`, `api/bot_log_service.py` | Bot Log |
| 8 | `api/current_decision_router.py` | Current Decision |
| 9 | `api/dashboard_router.py`, `api/dashboard_analytics_router.py` | Dashboard |
| 10 | `api/monitoring_router.py`, `api/monitoring_mapper.py` | Monitoring |
| 11 | `api/portfolio_router.py` | Portfolio |
| 12 | `api/shadow_dashboard_router.py` | Shadow Dashboard |
| 13 | `api/compat_router.py` | Legacy Compatibility |
| 14 | `api/scanner_mapper.py`, `api/signal_mapper.py`, `api/option_chain_mapper.py`, `api/broker_mapper.py` | API Mappers |
| 15 | `api/models.py` | API Models |
| 16 | `layer0/infrastructure_validator.py`, `layer0/health_manager.py` | Layer 0 |
| 17 | `layer0_system/*` (6 files) | Storage System |
| 18 | `layer2_runtime/*` (7 files) | Runtime |
| 19 | `layer3_optionchain/analytics_service.py`, `chain_builder.py`, `expiry_manager.py`, `iv_engine.py`, `strike_selector.py` | Option Chain |
| 20 | `layer4_features/market_state_store.py` (different impl) | Features |
| 21 | `layer5_scanners/scanner_runtime.py`, `scanner_registry.py`, `candidate_ranker.py`, `scanner_enhancer.py` | Scanners |
| 22 | `layer6_probability/*` (7+ files) | Probability |
| 23 | `layer7_signals/confirmation_engine.py`, `entry_signal.py`, `exit_signal.py`, `risk_filter.py` | Signals |
| 24 | `layer8_risk/risk_runtime.py`, `capital_manager.py` | Risk |
| 25 | `layer9_execution/auto_trading.py`, `order_builder.py`, `order_manager.py`, `trailing_stop.py`, `slippage_engine.py` | Execution |
| 26 | `layer10_outcomes/*` (9 files) | Outcomes |
| 27 | `layer11_analytics/scanner_metrics.py`, `statistics.py`, `analytics_runtime.py`, `analytics_registry.py` | Analytics |
| 28 | `layer12_patterns/*` (6 files) | Patterns |
| 29 | `layer13_library/*` (6 files) | Pattern Library |
| 30 | `layer14_learning/*` (8 files) | Learning |
| 31 | `layer15_governance/*` (8 files) | Governance |
| 32 | `layer16_explainability/*` (9 files) | Explainability |
| 33 | `layer17_strategy/*` (8 files) | Strategy |
| 34 | `layer18_portfolio/*` (13 files) | Portfolio |
| 35 | `layer19_capital/*` (12 files) | Capital |
| 36 | `layer20_market_memory/*` (6 files) | Market Memory |
| 37 | `layer21_research/*` (13 files) | Research |
| 38 | `layer22_promotion/*` (6 files) | Promotion |
| 39 | `layer23_monitoring/*` (3 files) | Monitoring |
| 40 | `mock_market/market_feed.py` | Mock |
| 41 | `qa/trading_harness.py` | QA |

---

## 15. Critical Observations

### 15.1 Broker Module — Completely Legacy-Only
The **Zerodha broker integration** (`KiteClient`, `SessionManager`, `ZerodhaAuth`) is entirely legacy. `backend_v2` has no native broker adapter — it imports these from `backend.*`. This is the single most critical gap for legacy dependency removal.

### 15.2 Application Lifecycle — Legacy-Only
`ApplicationLifecycle` / `app_lifecycle` from `backend.core.application_lifecycle` has no replacement in `backend_v2`. The `LifecycleManager` is a different construct. The `shutdown_event` mechanism is still only in legacy.

### 15.3 Market Calendar — Legacy-Only
`MarketCalendar` from `backend.market` has no equivalent in `backend_v2`.

### 15.4 TickNormalizer — Nearly Identical Duplicate
The `TickNormalizer` in `backend/core/tick_normalizer.py` and `backend_v2/layer1_market/tick_normalizer.py` are virtually the same code (copy-pasted). This should be consolidated.

### 15.5 EventBus — Similar but Not Identical
Both `backend/event_bus.py` and `backend_v2/core/event_bus.py` implement in-memory pub/sub. The `backend_v2` version is more robust (with `asyncio.gather`, task exception logging, sync callback offloading).

### 15.6 API Routes — Full Parity with Compatibility Layer
All legacy API routes have been replicated in `backend_v2/api/` via the `compat_router.py` and the dedicated routers. The legacy routers in `backend/api/routes/` (26 files) are mostly superseded.

### 15.7 Layer 13 (Pattern Library) — Legacy Has More Granular Components
The legacy `backend/layer13/` has 7 specialized modules (PatternAging, PatternConfidenceTracker, PatternFeed, PatternPromoter, PatternPublisher, PatternRanker, PatternUsageTracker). The `backend_v2/layer13_library/` consolidates into 4 modules (LibraryManager, LibraryRegistry, LibraryRuntime, PatternLibrary, PatternRepository, PatternVersioning). These are architectural refactors, not exact duplicates.

---

## 16. Migration Priority Summary

| Priority | Module Group | Legacy → v2 Action | Count |
|---|---|---|---|
| P0 | **Broker** (`KiteClient`, `SessionManager`, `ZerodhaAuth`) | Build broker adapter in v2 | 3 |
| P0 | **Application Lifecycle** (`ApplicationLifecycle`) | Build shutdown_event replacement in v2 | 1 |
| P1 | **Market Calendar** (`MarketCalendar`) | Build market calendar in v2 | 1 |
| P1 | **Settings** (legacy `backend.config.settings`) | Switch `market_feed.py` to v2 settings | 1 |
| P1 | **TickNormalizer** | Eliminate duplicate (both are identical) | 1 |
| P2 | **Legacy Pattern Library** (7 granular modules) | Already refactored in v2, safe to deprecate | 7 |
| P2 | **Legacy Analytics Engines** (10 engines) | Not ported; decide if needed | 10 |
| P2 | **Legacy AI Modules** (7 engines) | Not ported; decide if needed | 7 |
| P3 | **Legacy API Routes** (26 files) | All superseded by v2 compat layer | 26 |
| P3 | **Legacy Test Validators** (80+ files) | Not ported; decision deferred | 80+ |

