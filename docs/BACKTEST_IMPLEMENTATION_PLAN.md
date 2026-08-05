# Backtesting Implementation Plan
## Goal
Design a distributed backtesting subsystem for `backend_v2` that treats backtesting as a primary producer for the AI trading platform, not as a UI page.

This plan preserves the `/api/v2/backtest` contract while elevating the runtime architecture into a scalable, orchestrated subsystem that feeds the existing event-driven AI pipeline.
---
## Scope
- Keep the `/api/v2/backtest` endpoints and frontend contract intact.
- Backtesting is an institutional AI data source, not a page feature.
- Design a distributed `BacktestOrchestrator` managing many concurrent runs through `BacktestWorkerRuntime` instances.
- Design a `HistoricalReplayRuntime` so every engine sees live-like replayed market data.
- Design a `BacktestExecutionEngine` that reuses the live decision pipeline through feature engineering, scanners, probability, signals, risk, and capital allocation.
- Support multi-asset backtesting for indices, futures, stock options, and cash equities across expiries.
- Build architecture before implementation; implementation is deferred until design is approved.
---
## Architectural Milestones
### 1. Define the Backtest orchestration layer
- Introduce `BacktestOrchestrator` as the coordinator for all backtest work.
- Responsibilities:
  - run scheduling and prioritization
  - worker allocation and pool management
  - historical data partitioning
  - concurrency control and isolation
  - checkpointing and restart recovery
  - cancellation, resume, and replay semantics
  - progress aggregation and runtime monitoring
  - resource monitoring and throttling
- Each run executes inside an independent `BacktestWorkerRuntime`.

### 2. Define backtest worker runtime semantics
- `BacktestWorkerRuntime` is the isolated execution unit for a single run or sub-run.
- Responsibilities:
  - execute one run segment with full runtime isolation
  - maintain run-local state and checkpoints
  - publish worker lifecycle and progress events
  - cooperate with the orchestrator for cancellation and resume
- Worker runtimes must be reusable across strategies, symbols, expiries, and time windows.

### 2a. Add Strategy Sandbox Runtime
- Introduce `StrategySandboxRuntime` as a dedicated isolation layer.
- Responsibilities:
  - load strategy plugins dynamically
  - execute strategies in isolation
  - prevent shared state contamination
  - support versioned strategies and hot-swapping strategy versions
  - enforce execution timeouts and capture execution exceptions without terminating the worker
- Pipeline must be:
  - HistoricalReplayRuntime / ReplayMarketFeed
  - Feature Engineering
  - StrategySandboxRuntime
  - Signal Engine
  - Risk Engine
  - Execution Simulator

### 3. Add a Historical Replay Runtime
- Introduce `HistoricalReplayRuntime` as the live-data replay layer.
- Responsibilities:
  - tick replay, candle replay, option chain replay, VIX replay, PCR replay, Greeks replay, OI replay
  - timestamp synchronization across symbols, expiries, and asset classes
  - ensure every downstream engine believes it is running on live data
  - emit canonical runtime events like `TICK_UPDATE_EVENT`, `OPTION_CHAIN_UPDATED_EVENT`, `VIX_UPDATE_EVENT`, `PCR_UPDATE_EVENT`, `GREEKS_UPDATE_EVENT`, and `OI_UPDATE_EVENT`

### 3a. Split replay timing from feed delivery
- Introduce `ReplayClock` and `ReplayMarketFeed`.
- `ReplayClock` owns timestamps, replay speed, pause, fast-forward, rewind, and deterministic timing.
- `ReplayMarketFeed` owns market feeds for option chains, futures, equities, VIX, Greeks, OI, and PCR.
- Every runtime component consumes `ReplayClock`.

### 3b. Add Dataset Versioning
- Introduce `DatasetRegistry`.
- Every backtest run references dataset versions: `dataset_version`, `market_snapshot_version`, `option_chain_version`, and `corporate_action_version`.
- This ensures every result is reproducible forever.

### 3c. Add Simulation Modes
- Introduce `SimulationMode`.
- Supported modes: `BAR_CLOSE`, `INTRABAR`, `TICK`, `HYBRID`, `LIVE_REPLAY`.
- Every backtest run stores its simulation mode.

### 4. Add a Backtest Execution Engine
- Introduce `BacktestExecutionEngine` as the historical execution path that mirrors live trading.
- Execution pipeline must be:
  - Historical Feed
  - Feature Engineering
  - StrategySandboxRuntime
  - Signal Engine
  - Risk Engine
  - Execution Simulator
  - Broker Simulator
  - OutcomeEvaluator
- No duplicated strategy logic: reuse the same live decision pipeline and strategy code.

### 4a. Add Strategy Registry
- Introduce `StrategyRegistry`.
- Every strategy includes metadata, required indicators/features, supported assets/expiries, risk profile, AI tags, promotion status, and versioning.
- `PromotionEngine` consumes the registry.

### 4b. Add Experiment Runtime
- Introduce `ExperimentRuntime`.
- One experiment owns large batches of backtests and metadata.
- Responsibilities:
  - parameter sweeps
  - hyperparameter search
  - optimization
  - A/B testing
  - statistical significance
- The flow becomes:
  - `Experiment` → `BacktestOrchestrator` → workers
  instead of `Run` → workers

### 4c. Add Resource Scheduler
- Introduce `ResourceScheduler`.
- Responsibilities:
  - CPU, RAM, GPU allocation
  - worker allocation
  - queue prioritization
  - fair scheduling
  - throttling
  - future distributed execution

### 4d. Add Event Sourcing
- Introduce `BacktestEventStore` alongside `BacktestRepository`.
- Store events: `RunCreated`, `ReplayStarted`, `WorkerAssigned`, `TradeGenerated`, `TradeExecuted`, `PositionClosed`, `CheckpointSaved`, `RunCompleted`, `RunCancelled`.
- Enable exact replay of historical runs from event streams.

### 5. Integrate with the AI pipeline
- Completed backtest outcomes must flow into the existing runtime chain:
  - OutcomeEvaluator
  - OutcomeRuntime
  - AnalyticsManager
  - PatternDiscovery / PatternManager
  - PatternLibrary
  - LearningRuntime
  - AdaptiveLearning
  - Explainability
  - PromotionEngine
  - ResearchRuntime
  - Strategy Ranking
- There must be no separate backtest-only learning path.

### 6. Add strategy benchmarking
- Introduce `StrategyBenchmarkRuntime`.
- Responsibilities:
  - compare strategies and parameter sets
  - rank strategies by performance and robustness
  - support walk-forward validation, cross-validation, and out-of-sample validation
  - generate deployment and promotion recommendations
- This runtime becomes the bridge between backtesting and promotion.

### 7. Define repository architecture
- Use `BacktestRepository` as the authoritative backtest store.
- It must hold:
  - run metadata and lifecycle state
  - parameter sets and strategy versions
  - trade history and equity curves
  - replay checkpoints and partition state
  - performance metrics and risk metrics
  - AI explanations and promotion status
- Do not reduce this to a simple `BacktestRunRepository`.

### 8. Expand runtime events
- Extend EventBus with large-scale orchestration events:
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
- These events enable observability, progress aggregation, deterministic replay, and worker isolation.

### 9. Validate production readiness at scale
- Add validation beyond API tests:
  - deterministic replay
  - dataset reproducibility
  - strategy reproducibility
  - replay latency
  - memory stability
  - worker isolation
  - CPU scaling
  - multi-core scaling
  - restart recovery and checkpoint resume
  - event ordering
  - repository consistency
  - event store consistency
  - strategy sandbox isolation
  - experiment reproducibility
  - promotion reproducibility
- The backtest subsystem must be testable as a distributed runtime, not only as an API.

### 10. Keep frontend contract stable
- Preserve `/api/v2/backtest` routes and response fields until architecture approval is complete.
- The frontend remains a consumer of the backtest subsystem, not its definition.

### 11. Define future scale targets
- Support 5,000+ concurrent backtests.
- Support 10,000+ strategies.
- Support millions of simulated trades.
- Support multi-year replay.
- Support multi-asset replay.
- Support multi-expiry replay.
- Support walk-forward optimization and portfolio-level backtesting.
- Be architected for future distributed execution across multiple nodes without redesign.
---
## Proposed New Services and Components
- `BacktestOrchestrator`
- `BacktestWorkerRuntime`
- `HistoricalReplayRuntime`
- `BacktestExecutionEngine`
- `ExecutionSimulator`
- `BrokerSimulator`
- `BacktestRepository`
- `StrategyBenchmarkRuntime`
- `BacktestProjectionService`
- `backtest_router` (thin adapter)
---
## Approval Criteria
- The design documents describe a distributed backtesting subsystem, not a single-run manager.
- The runtime architecture includes orchestrator, worker runtime, replay runtime, execution engine, and repository topology.
- Event design supports large-scale orchestration and observability.
- AI pipeline integration is explicit and confirms no separate backtest learning path.
- Implementation remains deferred until architecture is finalized.
---
## Next Milestone
Finalize `BACKTEST_RUNTIME_ARCHITECTURE.md` and align all backtesting docs to the distributed subsystem design. Implementation begins only after this architecture is approved.
