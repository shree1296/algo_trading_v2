# Backtest Component Contracts
## Purpose
Define formal interface contracts for every runtime component in the distributed backtesting subsystem. These contracts specify methods, responsibilities, and expected behavior without implementation detail.
---
## BacktestOrchestrator
Methods:
- `start(experiment_id: str, run_config: RunConfig) -> RunId`
- `pause(run_id: str) -> PauseReceipt`
- `resume(run_id: str) -> ResumeReceipt`
- `cancel(run_id: str) -> CancelReceipt`
- `status(run_id: str) -> RunStatus`
- `metrics(run_id: str) -> RunMetrics`
- `shutdown() -> None`

Responsibilities:
- accept and validate backtest requests
- schedule and coordinate worker runtimes
- manage checkpoints, retries, and cancellation
- publish orchestration lifecycle events
- maintain authoritative run state for the event bus
---
## BacktestWorkerRuntime
Methods:
- `start(worker_id: str, run_id: str, partition: RunPartition) -> WorkerStatus`
- `pause() -> PauseReceipt`
- `resume() -> ResumeReceipt`
- `cancel() -> CancelReceipt`
- `status() -> WorkerStatus`
- `metrics() -> WorkerMetrics`
- `shutdown() -> None`

Responsibilities:
- execute a single backtest partition in isolation
- maintain worker-local state, replay position, and checkpoints
- publish worker lifecycle and progress events
- handle worker-level failure, recovery, and cancellation
---
## ReplayRuntime
Methods:
- `initialize(dataset_version: str, replay_window: TimeRange, simulation_mode: SimulationMode) -> None`
- `start() -> ReplayStatus`
- `pause() -> PauseReceipt`
- `resume() -> ResumeReceipt`
- `checkpoint() -> CheckpointReceipt`
- `status() -> ReplayStatus`
- `shutdown() -> None`

Responsibilities:
- load and validate historical market data
- emit canonical replay events through the event bus
- synchronize replay time across assets and expiries
- preserve deterministic replay semantics and recovery state
---
## ExecutionEngine
Methods:
- `initialize(config: ExecutionConfig) -> None`
- `execute(run_state: RuntimeState, market_event: MarketEvent) -> ExecutionResult`
- `pause() -> PauseReceipt`
- `resume() -> ResumeReceipt`
- `checkpoint() -> CheckpointReceipt`
- `status() -> ExecutionStatus`
- `shutdown() -> None`

Responsibilities:
- mirror the live decision pipeline for historical simulation
- process feature engineering, signals, risk, and trade generation
- hand trades to `BrokerSimulator` for execution modeling
- publish canonical execution events to the event bus
---
## Sandbox
Methods:
- `load_strategy(strategy_id: str, version: str) -> StrategyHandle`
- `execute(strategy_handle: StrategyHandle, inputs: StrategyInputs) -> StrategyDecision`
- `validate(strategy_handle: StrategyHandle) -> StrategyValidationResult`
- `pause() -> PauseReceipt`
- `resume() -> ResumeReceipt`
- `status() -> SandboxStatus`
- `shutdown() -> None`

Responsibilities:
- load strategy binaries or plugins in isolation
- enforce execution time, resource, and security boundaries
- capture and expose failures without contaminating shared state
- return deterministic strategy decisions and explanation metadata
---
## Repository
Methods:
- `save_run_metadata(run_id: str, metadata: RunMetadata) -> None`
- `get_run_metadata(run_id: str) -> RunMetadata`
- `list_runs(filter: RunQuery) -> list[RunSummary]`
- `save_checkpoint(checkpoint: Checkpoint) -> None`
- `load_checkpoint(run_id: str, worker_id: str) -> Checkpoint | None`
- `save_trade(trade: TradeRecord) -> None`
- `list_trades(run_id: str) -> list[TradeRecord]`
- `save_equity_curve(curve: EquityCurve) -> None`
- `get_equity_curve(run_id: str) -> EquityCurve`
- `save_performance_metrics(metrics: PerformanceMetrics) -> None`
- `get_performance_metrics(run_id: str) -> PerformanceMetrics`
- `save_risk_metrics(metrics: RiskMetrics) -> None`
- `get_risk_metrics(run_id: str) -> RiskMetrics`
- `save_replay_position(position: ReplayPosition) -> None`
- `get_replay_position(run_id: str, worker_id: str) -> ReplayPosition`
- `save_promotion_history(record: PromotionHistory) -> None`
- `get_promotion_history(run_id: str) -> list[PromotionHistory]`
- `shutdown() -> None`

Responsibilities:
- persist authoritative run state and derived results
- support durable recovery from checkpoints and replay positions
- serve projection layer reads without business logic
- separate logical ownership of run metadata, checkpoints, trades, curves, metrics, and promotion history
---
## Notes
- Contracts are intentionally minimal and stable.
- Any additional helper methods should be added only after the core contract is agreed.
- No business logic or calculation should be performed inside projection-oriented repository reads.
---
