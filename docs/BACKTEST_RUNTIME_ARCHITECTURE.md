# Backtest Runtime Architecture
## Purpose
Document the distributed backtesting subsystem architecture for `backend_v2`, including orchestration, worker runtime, replay, execution, repositories, and event topology.

This file is the architecture reference that must be approved before implementation begins.
---
## Architectural Goals
- Treat backtesting as a first-class, distributed AI producer.
- Preserve the existing `/api/v2/backtest` frontend contract.
- Reuse the existing shared runtime pipeline for outcomes, analytics, patterns, and learning.
- Provide deterministic, live-like historical replay across symbols, asset classes, and expiries.
- Reuse dataset versioning, market snapshots, option chain versions, and corporate action versions for reproducibility.
- Support experiment-first orchestration, strategy sandboxing, and material scale without redesign.
- Provide observability, checkpointing, restart recovery, and institutional certification.
---
## Core Components
### BacktestOrchestrator
Responsibilities:
- Accept backtest run requests from the API layer.
- Partition and schedule work across `BacktestWorkerRuntime` instances.
- Manage worker pools, concurrency limits, priorities, and cancellation.
- Coordinate replay segments, checkpointing, batch completion, and run retry.
- Publish orchestration-level events to the event bus.

### BacktestWorkerRuntime
Responsibilities:
- Execute a single run or a partition of a run in isolation.
- Maintain worker-local state and replay position.
- Process canonical runtime events from `HistoricalReplayRuntime`.
- Drive the `BacktestExecutionEngine` and `BrokerSimulator`.
- Publish worker lifecycle, progress, failure, and checkpoint events.

### HistoricalReplayRuntime
Responsibilities:
- Serve historical market data as live-like events.
- Replay ticks, candles, option chains, Greeks, PCR, implied volatility, open interest, and other market signals.
- Synchronize timestamps across asset classes and expiries.
- Emit canonical update events consumed by downstream engines.
- Support deterministic replay and repeatable test runs.

### ReplayClock
Responsibilities:
- Own timestamp progression, replay speed, pause, fast-forward, rewind, and deterministic timing.
- Provide a common clock service consumed by all runtime components.
- Decouple replay timing from data feed delivery.
- Ensure consistent time semantics across backtest workers and replay sessions.

### ReplayMarketFeed
Responsibilities:
- Own market data feeds for option chains, futures, equities, VIX, Greeks, open interest, and PCR.
- Subscribe to `ReplayClock` for deterministic delivery.
- Provide reusable market feed infrastructure to all backtest workers.
- Isolate feed generation from execution semantics.

### DatasetRegistry
Responsibilities:
- Register and version historical datasets, market snapshots, option chains, corporate actions, and data quality attributes.
- Expose `dataset_version`, `market_snapshot_version`, `option_chain_version`, and `corporate_action_version`.
- Ensure every run references reproducible dataset versions.
- Enable dataset discovery, auditing, and replay consistency.

### StrategyRegistry
Responsibilities:
- Register strategy definitions, metadata, and supported runtime requirements.
- Track `id`, `version`, `author`, `creation_date`, `required_indicators`, `required_features`, `supported_assets`, `supported_expiries`, `risk_profile`, `AI_tags`, and `promotion_status`.
- Provide a canonical source for strategy promotion and reuse.
- Feed the `PromotionEngine` and experiment planning.

### StrategySandboxRuntime
Responsibilities:
- Load strategy plugins dynamically and execute them in isolation.
- Prevent shared state contamination between strategies.
- Support versioned strategies and hot-swapping strategy versions.
- Enforce execution timeouts and capture execution exceptions without terminating the worker.
- Feed strategy decisions into the `Signal Engine` while preserving isolation.

### ExperimentRuntime
Responsibilities:
- Own experiment metadata, parameter sweeps, hyperparameter search, optimization, A/B testing, and statistical significance evaluation.
- Coordinate large experiment batches instead of individual runs.
- Create and manage experiments that contain hundreds or thousands of backtests.
- Drive `BacktestOrchestrator` with experiment-specific policies.

### ResourceScheduler
Responsibilities:
- Allocate CPU, RAM, GPU, and worker resources.
- Perform fair scheduling, queue prioritization, and throttling.
- Enable future distributed execution across multiple nodes.
- Decouple resource management from the orchestrator.

### BacktestEventStore
Responsibilities:
- Store event-sourced backtest lifecycle events such as `RunCreated`, `ReplayStarted`, `WorkerAssigned`, `TradeGenerated`, `TradeExecuted`, `PositionClosed`, `CheckpointSaved`, `RunCompleted`, and `RunCancelled`.
- Enable exact replay of historical runs from event streams.
- Provide event consistency and auditability.
- Complement `BacktestRepository` with event sourcing.

### BacktestExecutionEngine
Responsibilities:
- Mirror the live trading pipeline using the same feature engineering, scanner, probability, brain, signal, risk, and allocation logic.
- Execute the strategy sandbox pipeline:
  - HistoricalReplayRuntime / ReplayMarketFeed
  - Feature Engineering
  - StrategySandboxRuntime
  - Signal Engine
  - Risk Engine
  - Execution Simulator
  - BrokerSimulator
- Generate trade instructions and orders from replayed market state.
- Simulate broker execution, including slippage and fills, via `BrokerSimulator`.
- Emit canonical lifecycle events aligned with live trading.

### BrokerSimulator
Responsibilities:
- Simulate order execution against replayed market data.
- Model fills, partial fills, slippage, and position state.
- Expose executed trades to the outcome evaluation pipeline.

### OutcomeEvaluator / OutcomeRuntime / OutcomeManager
Responsibilities:
- Evaluate each simulated prediction or trade against historical prices.
- Persist outcomes and resolved trade lifecycle events.
- Publish `OUTCOME_RESOLVED_EVENT` into the shared event bus.
- Ensure backtest-generated outcomes are indistinguishable from live runtime outcomes.

### AnalyticsManager
Responsibilities:
- Compute backtest performance metrics from persisted outcomes.
- Provide equity curves, risk summaries, drawdown, returns, and calibration metrics.
- Publish `ANALYTICS_UPDATED_EVENT` for downstream subscribers.

### PatternManager / LearningRuntime
Responsibilities:
- Consume backtest-generated outcome and analytics events.
- Produce insights, pattern signals, and learning updates.
- Ensure backtest results contribute to the shared AI knowledge graph.

### BacktestRepository
Responsibilities:
- Store backtest run metadata, parameters, strategy configuration, and lifecycle state.
- Persist trade history, equity curves, metrics, risk summaries, checkpoints, and provenance.
- Support query patterns for the backtest API projection service.

### StrategyBenchmarkRuntime
Responsibilities:
- Compare strategy variants and parameter sets.
- Rank strategies by performance, robustness, and out-of-sample validation.
- Support walk-forward validation, cross-validation, and benchmark reporting.
- Feed promotion and deployment recommendations into the AI pipeline.
---
## Event Topology
### Orchestration Events
- `BACKTEST_WORKER_STARTED`
- `BACKTEST_WORKER_FINISHED`
- `BACKTEST_WORKER_FAILED`
- `BACKTEST_CHECKPOINT`
- `BACKTEST_REPLAY_POSITION`
- `BACKTEST_BATCH_COMPLETED`
- `BACKTEST_STRATEGY_COMPLETED`
- `BACKTEST_ALL_RUNS_COMPLETED`
- `BACKTEST_CANCELLED`
- `BACKTEST_RESUMED`
- `BACKTEST_REPLAY_FINISHED`

### Canonical Runtime Events
- `TICK_UPDATE_EVENT`
- `OPTION_CHAIN_UPDATED_EVENT`
- `VIX_UPDATE_EVENT`
- `PCR_UPDATE_EVENT`
- `GREEKS_UPDATE_EVENT`
- `OI_UPDATE_EVENT`
- `TRADE_EXECUTED_EVENT`
- `POSITION_CLOSED_EVENT`
- `PREDICTION_EVALUATED_EVENT`
- `OUTCOME_RESOLVED_EVENT`
- `ANALYTICS_UPDATED_EVENT`

### Event Consumers
- `BacktestProjectionService` consumes orchestration and run state events for API responses.
- `OutcomeRuntime` consumes prediction and trade lifecycle events for persistence.
- `AnalyticsManager` consumes outcome events to compute metrics.
- `PatternManager` and `LearningRuntime` consume prediction and analytics events for insight generation.
- `StrategyBenchmarkRuntime` consumes run completion and performance events for ranking.
---
## Data Flow
1. API receives a backtest request through `backtest_router`.
2. `ExperimentRuntime` or `BacktestOrchestrator` validates parameters and creates a run or experiment record in `BacktestRepository` and `BacktestEventStore`.
3. The run references versioned data via `DatasetRegistry` and a simulation mode via `SimulationMode`.
4. `ResourceScheduler` allocates worker capacity and schedules the execution.
5. `BacktestOrchestrator` allocates one or more `BacktestWorkerRuntime` instances.
6. `ReplayClock` drives deterministic time progression.
7. `ReplayMarketFeed` delivers replayed market data feeds subscribed to `ReplayClock`.
8. Worker runtimes consume replay events and drive the `BacktestExecutionEngine`.
9. `BacktestExecutionEngine` sends data through `Feature Engineering`, `StrategySandboxRuntime`, `Signal Engine`, `Risk Engine`, and `Execution Simulator`.
10. The execution simulator emits orders to `BrokerSimulator`.
11. `OutcomeEvaluator` evaluates the resulting predictions/trades against historical prices.
12. `OutcomeRuntime` persists outcomes and triggers `OUTCOME_RESOLVED_EVENT`.
13. `AnalyticsManager` computes metrics and publishes `ANALYTICS_UPDATED_EVENT`.
14. `PatternManager`, `LearningRuntime`, and `StrategyBenchmarkRuntime` consume events and update their own state.
15. AI Meta-flow components such as `Meta AI`, `Strategy Optimizer`, `Parameter Optimizer`, and `Promotion Engine` consume learning and experiment results.
16. `BacktestProjectionService` answers API queries from `BacktestRepository`, persisted outcomes, and computed analytics.
---
## Runtime Lifecycle
- The backtest subsystem is registered in `core.lifecycle.LifecycleManager`.
- The orchestrator and worker runtimes must initialize during startup.
- Each worker runtime is trackable and cancellable by the orchestrator.
- Checkpointing enables long-run resume and fault recovery.
- Worker-level progress updates are aggregated into run-level status.
---
## API Contract Preservation
- The backtest page continues to call existing endpoints.
- `backtest_router` becomes a thin adapter.
- `BacktestProjectionService` preserves response shapes while switching payload sources from mock generation to runtime-backed persistence.
- The architecture must avoid any changes to endpoint semantics until the migration is coordinated with the frontend.
---
## Production Readiness Requirements
- Deterministic replay results for repeated runs.
- Dataset reproducibility through versioned data references.
- Strategy reproducibility across versions and sandboxed execution.
- Replay latency and timing determinism.
- Memory stability and worker isolation.
- CPU and multi-core scaling.
- Restart recovery and checkpoint resume.
- Event ordering and event store consistency.
- Repository consistency and auditability.
- Strategy sandbox isolation.
- Experiment reproducibility and promotion reproducibility.
- Integration with existing analytics, learning, and pattern pipelines.
- Benchmarking and promotion-ready strategy evaluation.
---
## Scale Target
- Support 5,000+ concurrent backtests.
- Support 10,000+ strategies.
- Support millions of simulated trades.
- Support multi-year replay.
- Support multi-asset replay.
- Support multi-expiry replay.
- Support walk-forward optimization and portfolio-level backtesting.
- Be architected for future distributed execution across multiple nodes without redesign.
---
## AI Feedback Loop
- Outcome
- Analytics
- Pattern Discovery
- Learning
- Meta AI
- Strategy Optimizer
- Parameter Optimizer
- Promotion Engine
- Registry
- Next Experiment
---
## Approval Criteria
- Architecture is documented as a distributed subsystem with orchestrator, workers, replay, execution, repository, and benchmark components.
- Event topology supports both orchestration and canonical runtime flows.
- A single backtest run is not the default design; distributed partitioning is.
- Implementation is deferred until this architecture is approved.
