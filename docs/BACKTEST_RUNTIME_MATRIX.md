# Backtesting — Runtime Ownership Matrix
## Certification Status
**Status:** PROVISIONAL ARCHITECTURAL DESIGN — AWAITING DISTRIBUTED BACKTEST SUBSYSTEM SPECIFICATION
**Overall Readiness Score:** 32/100
---
## Executive Summary
The current `backend_v2/api/backtest_router.py` is a UI-facing mock, and the existing design centers around a single runtime path. Institutional backtesting must instead be a distributed subsystem with orchestration, worker runtimes, historical replay, and live-pipeline execution parity.

A production-ready architecture must make backtesting a first-class AI producer that feeds the same downstream platform as live trading while supporting thousands of concurrent runs across symbols, strategies, expiries, and years.
---
## Widget Inventory Matrix
| Widget | Frontend Hook (approx.) | REST Endpoint | Projection Getter | Runtime Owner | Engine / Data Source |
|---|---|---|---|---|---|
| Backtest configuration form | `useBacktestConfig()` | `/api/v2/backtest/configuration` | `get_configuration()` | `BacktestProjectionService` | UI config template |
| Backtest run submission | `useBacktestRun()` | `/api/v2/backtest/run` | `submit_run()` | `BacktestOrchestrator` | `HistoricalReplayRuntime` |
| Run status / progress | `useBacktestStatus()` | `/api/v2/backtest/{run_id}/status` | `get_status()` | `BacktestProjectionService` | orchestrator metadata store |
| Trades ledger | `useBacktestTrades()` | `/api/v2/backtest/{run_id}/trades` | `get_trades()` | `BacktestRepository` / `BacktestProjectionService` | `OutcomeRuntime` |
| Equity curve | `useBacktestEquity()` | `/api/v2/backtest/{run_id}/equity` | `get_equity()` | `AnalyticsManager` | `PerformanceEngine` |
| Performance metrics | `useBacktestMetrics()` | `/api/v2/backtest/{run_id}/metrics` | `get_metrics()` | `AnalyticsManager` | `PerformanceEngine` |
| Risk summary | `useBacktestRisk()` | `/api/v2/backtest/{run_id}/risk` | `get_risk()` | `AnalyticsManager` | `AccuracyEngine`, `CalibrationEngine` |
| Strategy insights | `useBacktestInsights()` | `/api/v2/backtest/{run_id}/insights` | `get_insights()` | `LearningRuntime` / `PatternManager` | `PatternDiscovery`, `FeatureImportance` |
| Run history list | `useBacktestHistory()` | `/api/v2/backtest/history` | `get_history()` | `BacktestProjectionService` | `BacktestRepository` |
---
## Component Ownership Matrix
| UI Component | Frontend Hook | REST API | Router | Projection Service | Runtime | Engine / Owner | EventBus | Data Source |
|---|---|---|---|---|---|---|---|---|
| Backtest page | n/a | `backtest_router` | thin router | `BacktestProjectionService` | `BacktestOrchestrator` / `ExperimentRuntime` | `BacktestExecutionEngine` | orchestration + live pipeline events | replayed historical market data |
| Run progress | `useBacktestStatus()` | `/status` | route delegate | `BacktestProjectionService` | `BacktestOrchestrator` | `BacktestWorkerRuntime` | `BACKTEST_WORKER_*` events | orchestration metadata |
| Trade list | `useBacktestTrades()` | `/trades` | route delegate | `BacktestProjectionService` | `OutcomeRuntime` | `OutcomeRepository` | `OUTCOME_RESOLVED_EVENT` | persisted outcomes |
| Equity curve | `useBacktestEquity()` | `/equity` | route delegate | `BacktestProjectionService` | `AnalyticsManager` | `PerformanceEngine` | `OUTCOME_RESOLVED_EVENT` | persisted outcome history |
| Metrics summary | `useBacktestMetrics()` | `/metrics` | route delegate | `BacktestProjectionService` | `AnalyticsManager` | `StatisticsEngine` | `OUTCOME_RESOLVED_EVENT` | persisted outcome history |
| Risk summary | `useBacktestRisk()` | `/risk` | route delegate | `BacktestProjectionService` | `AnalyticsManager` | `AccuracyEngine`, `CalibrationEngine` | `OUTCOME_RESOLVED_EVENT` | persisted outcome history |
| Insights | `useBacktestInsights()` | `/insights` | route delegate | `BacktestProjectionService` | `PatternManager` / `LearningRuntime` | `PatternDiscovery`, `FeatureImportance` | `PREDICTION_EVALUATED_EVENT`, `ANALYTICS_UPDATED_EVENT` | outcome & analytics history |
| Experiment metadata | n/a | `/api/v2/backtest/experiments` | route delegate | `BacktestProjectionService` | `ExperimentRuntime` | `StrategyRegistry`, `PromotionEngine` | `EXPERIMENT_*` events | registry + run store |
---
## EventBus Ownership Matrix
| Event | Publisher | Subscribers | Ownership Note |
|---|---|---|---|
| `EXPERIMENT_CREATED` | `ExperimentRuntime` | `BacktestOrchestrator`, monitoring, registry | experiment creation |
| `EXPERIMENT_COMPLETED` | `ExperimentRuntime` | `StrategyBenchmarkRuntime`, promotion, research | experiment completion |
| `BACKTEST_WORKER_STARTED` | `BacktestWorkerRuntime` | orchestrator, monitoring, runtime observers | worker lifecycle start |
| `BACKTEST_WORKER_FINISHED` | `BacktestWorkerRuntime` | orchestrator, monitoring, runtime observers | worker completion |
| `BACKTEST_WORKER_FAILED` | `BacktestWorkerRuntime` | orchestrator, monitoring | worker failure |
| `BACKTEST_CHECKPOINT` | `BacktestWorkerRuntime` | orchestrator, runtime observers | checkpoint state |
| `BACKTEST_REPLAY_POSITION` | `HistoricalReplayRuntime` | `BacktestWorkerRuntime`, monitoring | replay position tracking |
| `BACKTEST_BATCH_COMPLETED` | `BacktestOrchestrator` | monitoring, strategy benchmark | batch-level completion |
| `BACKTEST_STRATEGY_COMPLETED` | `BacktestOrchestrator` | strategy benchmark, monitoring | strategy-level completion |
| `BACKTEST_ALL_RUNS_COMPLETED` | `BacktestOrchestrator` | monitoring, promotion, research | orchestration completion |
| `BACKTEST_CANCELLED` | `BacktestOrchestrator` / `BacktestWorkerRuntime` | monitoring, runtime observers | cancellation acknowledgment |
| `BACKTEST_REPLAY_FINISHED` | `HistoricalReplayRuntime` | `BacktestWorkerRuntime`, monitoring | replay end notification |
| `RUN_CREATED` | `BacktestOrchestrator` | `BacktestEventStore`, monitoring | run create event |
| `REPLAY_STARTED` | `BacktestOrchestrator` / `HistoricalReplayRuntime` | event store, monitoring | replay start event |
| `WORKER_ASSIGNED` | `ResourceScheduler` | orchestrator, event store | worker assignment |
| `TRADE_GENERATED` | `StrategySandboxRuntime` | `BacktestExecutionEngine`, event store | trade generation |
| `TRADE_EXECUTED_EVENT` | `BacktestExecutionEngine` | `OutcomeRuntime`, `PredictionLifecycleManager`, `PortfolioService`, event store | reuse live trade event shape |
| `POSITION_CLOSED_EVENT` | `BacktestExecutionEngine` | `OutcomeRuntime`, `PortfolioService`, event store | reuse live position lifecycle semantics |
| `PREDICTION_EVALUATED_EVENT` | `OutcomeEvaluator` | `OutcomeRuntime`, `PatternManager`, downstream analytics, event store | historical evaluation contract |
| `OUTCOME_RESOLVED_EVENT` | `OutcomeManager` | `AnalyticsManager`, `LearningService`, `OpportunitiesService`, `PortfolioService`, event store | authoritative outcome analytics |
| `ANALYTICS_UPDATED_EVENT` | `AnalyticsManager` | `LearningService`, `MarketMemoryRuntime`, `ResearchRuntime` | runtime analytics update |
---
## Runtime Ownership Matrix
| Capability | Owner | Status |
|---|---|---|
| Distributed orchestration | `BacktestOrchestrator` | proposed |
| Worker runtime execution | `BacktestWorkerRuntime` | proposed |
| Historical replay | `HistoricalReplayRuntime` | proposed |
| Backtest execution engine | `BacktestExecutionEngine` | proposed |
| Broker simulation | `BrokerSimulator` | proposed |
| Outcome evaluation | `OutcomeEvaluator` | exists |
| Outcome persistence | `OutcomeRuntime` | exists |
| Outcome publication | `OutcomeManager` | exists |
| Analytics computation | `AnalyticsManager` | exists |
| Pattern discovery | `PatternManager` | exists |
| Learning updates | `LearningRuntime` / `LearningManager` | exists |
| Strategy benchmarking | `StrategyBenchmarkRuntime` | proposed |
| Backtest repository | `BacktestRepository` | proposed |
| Runtime lifecycle registration | `core.lifecycle.LifecycleManager` | exists (needs registration) |
---
## API Ownership Matrix
| Endpoint | Contract Owner | Notes |
|---|---|---|
| `/api/v2/backtest/strategies` | `backtest_router` | config list; keep existing contract if page requires it |
| `/api/v2/backtest/configuration` | `BacktestProjectionService` | declarative UI config template |
| `/api/v2/backtest/run` | `BacktestOrchestrator` | submit run requests for orchestration |
| `/api/v2/backtest/{run_id}/status` | `BacktestProjectionService` | report live run state |
| `/api/v2/backtest/{run_id}/summary` | `BacktestProjectionService` | backtest KPI contract |
| `/api/v2/backtest/{run_id}/trades` | `BacktestProjectionService` | runtime trade ledger contract |
| `/api/v2/backtest/{run_id}/equity` | `BacktestProjectionService` | runtime equity curve contract |
| `/api/v2/backtest/{run_id}/metrics` | `BacktestProjectionService` | runtime performance metrics contract |
| `/api/v2/backtest/{run_id}/risk` | `BacktestProjectionService` | runtime risk summary contract |
| `/api/v2/backtest/{run_id}/insights` | `BacktestProjectionService` | runtime insight contract |
| `/api/v2/backtest/history` | `BacktestProjectionService` | run history listing |
---
## Service Ownership Matrix
| Service | Responsibility | Status |
|---|---|---|
| `backtest_router` | HTTP route layer | current mock / thin router |
| `BacktestProjectionService` | shape API response DTOs | proposed |
| `BacktestOrchestrator` | coordinate distributed backtest runs | proposed |
| `BacktestWorkerRuntime` | isolate per-run execution | proposed |
| `BacktestExecutionEngine` | mirror live decision pipeline | proposed |
| `StrategyBenchmarkRuntime` | compare strategies and produce deployment recommendations | proposed |
| `OutcomeEvaluator` | evaluate predicted trades from historical bars | existing |
| `OutcomeRuntime` | persist evaluated lifecycle events | existing |
| `OutcomeManager` | publish authoritative resolved outcomes | existing |
| `AnalyticsManager` | compute analytics from outcomes | existing |
| `PatternManager` | consume evaluated prediction events for patterns | existing |
| `LearningRuntime` | include backtest outcomes in learning projections | existing |
| `BacktestRepository` | backtest metadata and result storage | proposed |
| `PredictionRepository` | prediction persistence | existing |
| `OutcomeRepository` | outcome persistence | existing |
---
## Projection Ownership Matrix
| Projection Method | Business Logic | Status |
|---|---|---|
| `get_status()` | no | proposed |
| `get_trades()` | no | proposed |
| `get_equity()` | no | proposed |
| `get_metrics()` | yes, format / derived metrics | proposed |
| `get_risk()` | yes, format / derived risk | proposed |
| `get_insights()` | yes, derived narrative/summary | proposed |
| `get_history()` | no | proposed |
---
## Data Lineage Matrix
| Stage | Source |
|---|---|
| Backtest request | UI config + strategy parameters |
| Historical market data | `HistoricalReplayRuntime` / external historical data provider |
| Live-like feed | replay runtime emitting canonical events |
| Execution pipeline | `BacktestExecutionEngine` through production feature and decision stack |
| Trade lifecycle | `BacktestExecutionEngine` / `ExecutionSimulator` / `BrokerSimulator` |
| Outcome evaluation | `OutcomeEvaluator` + `PredictionRepository` |
| Outcome persistence | `OutcomeRuntime` / `PredictionRepository` / `OutcomeRepository` |
| Analytics | `AnalyticsManager` / `PerformanceEngine` |
| Pattern discovery | `PatternManager` / `PatternDiscovery` |
| Learning | `LearningRuntime` / `LearningManager` |
| Strategy benchmarking | `StrategyBenchmarkRuntime` |
| Projection / API response | `BacktestProjectionService` |
| Frontend | Backtesting UI widgets |
---
## Key Architectural Principles
- Treat backtesting as a distributed subsystem and primary AI producer.
- Preserve the frontend contract, but design the subsystem independently of the page.
- Reuse the live event-driven pipeline for execution, outcomes, analytics, and learning.
- Orchestrate work with workers, replay runtime, and event-based observability.
- Scale to thousands of runs, symbols, strategies, expiries, and years without redesign.

- Prioritize reuse of existing persistence stores and runtime subscriptions.
- Add explicit run lifecycle events only for backtest orchestration and observability.
---
## Current Gap Summary
- Backtest route is currently mock-only and not connected to event-driven runtime.
- There is no current historical simulation driver or runtime registration.
- `OutcomeEvaluator` exists but is not yet invoked by the backtest path.
- `AnalyticsManager` can already consume resolved outcomes but has no backtest-aware run metadata.
- Patterns, learning, explainability, and research can automatically consume backtest outcomes once the event flow is enabled.
