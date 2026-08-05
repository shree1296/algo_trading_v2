# Backtest Event Topology
## Purpose
Define the complete event bus flow for the distributed backtesting subsystem, including publisher/subscriber relationships, event lineage, replay lifecycle, event ordering guarantees, and recovery behavior.
---
## Event Categories
### Orchestration Events
- `EXPERIMENT_CREATED`
- `EXPERIMENT_COMPLETED`
- `RUN_CREATED`
- `WORKER_ASSIGNED`
- `BACKTEST_WORKER_STARTED`
- `BACKTEST_WORKER_FINISHED`
- `BACKTEST_WORKER_FAILED`
- `BACKTEST_CHECKPOINT`
- `BACKTEST_REPLAY_POSITION`
- `BACKTEST_BATCH_COMPLETED`
- `BACKTEST_STRATEGY_COMPLETED`
- `BACKTEST_ALL_RUNS_COMPLETED`
- `BACKTEST_CANCELLED`
- `BACKTEST_REPLAY_FINISHED`

### Replay Events
- `REPLAY_STARTED`
- `TICK_UPDATE_EVENT`
- `OPTION_CHAIN_UPDATED_EVENT`
- `VIX_UPDATE_EVENT`
- `PCR_UPDATE_EVENT`
- `GREEKS_UPDATE_EVENT`
- `OI_UPDATE_EVENT`

### Execution Events
- `TRADE_GENERATED`
- `TRADE_EXECUTED_EVENT`
- `POSITION_CLOSED_EVENT`
- `PREDICTION_EVALUATED_EVENT`
- `OUTCOME_RESOLVED_EVENT`
- `ANALYTICS_UPDATED_EVENT`

### Event Store Events
- `RunCreated`
- `ReplayStarted`
- `WorkerAssigned`
- `TradeGenerated`
- `TradeExecuted`
- `PositionClosed`
- `CheckpointSaved`
- `RunCompleted`
- `RunCancelled`
---
## Publisher / Subscriber Matrix
| Event | Publisher | Subscribers | Notes |
|---|---|---|---|
| `EXPERIMENT_CREATED` | `ExperimentRuntime` | `BacktestOrchestrator`, monitoring, `StrategyRegistry` | begins an experiment lifecycle |
| `EXPERIMENT_COMPLETED` | `ExperimentRuntime` | `StrategyBenchmarkRuntime`, `PromotionEngine`, `ResearchRuntime` | closes an experiment |
| `RUN_CREATED` | `BacktestOrchestrator` | `BacktestEventStore`, monitoring | records run metadata |
| `WORKER_ASSIGNED` | `ResourceScheduler` | `BacktestOrchestrator`, `BacktestEventStore` | worker allocation event |
| `BACKTEST_WORKER_STARTED` | `BacktestWorkerRuntime` | orchestrator, monitoring, runtime observers | worker execution begins |
| `REPLAY_STARTED` | `BacktestOrchestrator` / `HistoricalReplayRuntime` | `BacktestEventStore`, monitoring | replay begins |
| `BACKTEST_REPLAY_POSITION` | `HistoricalReplayRuntime` | `BacktestWorkerRuntime`, monitoring | replay progress snapshot |
| `TICK_UPDATE_EVENT` | `ReplayMarketFeed` | `FeatureEngineering`, `BacktestExecutionEngine`, `StrategySandboxRuntime` | market tick updates |
| `OPTION_CHAIN_UPDATED_EVENT` | `ReplayMarketFeed` | `StrategySandboxRuntime`, `ExecutionSimulator`, `BrokerSimulator` | option chain updates |
| `VIX_UPDATE_EVENT` | `ReplayMarketFeed` | `StrategySandboxRuntime`, `Risk Engine` | volatility updates |
| `PCR_UPDATE_EVENT` | `ReplayMarketFeed` | `StrategySandboxRuntime`, `Risk Engine` | put/call ratio updates |
| `GREEKS_UPDATE_EVENT` | `ReplayMarketFeed` | `StrategySandboxRuntime`, `Risk Engine` | Greeks updates |
| `OI_UPDATE_EVENT` | `ReplayMarketFeed` | `StrategySandboxRuntime`, `Risk Engine` | open interest updates |
| `TRADE_GENERATED` | `StrategySandboxRuntime` | `BacktestExecutionEngine`, `BacktestEventStore` | strategy-created trade intents |
| `TRADE_EXECUTED_EVENT` | `BacktestExecutionEngine` | `OutcomeRuntime`, `PredictionLifecycleManager`, `PortfolioService`, `BacktestEventStore` | executed trade event |
| `POSITION_CLOSED_EVENT` | `BacktestExecutionEngine` | `OutcomeRuntime`, `PortfolioService`, `BacktestEventStore` | position lifecycle event |
| `PREDICTION_EVALUATED_EVENT` | `OutcomeEvaluator` | `OutcomeRuntime`, `PatternManager`, analytics, `BacktestEventStore` | evaluation result |
| `OUTCOME_RESOLVED_EVENT` | `OutcomeManager` | `AnalyticsManager`, `LearningRuntime`, `PromotionEngine`, `BacktestEventStore` | resolved outcome analytics |
| `ANALYTICS_UPDATED_EVENT` | `AnalyticsManager` | `LearningRuntime`, `Meta AI`, `PromotionEngine`, `BacktestEventStore` | analytics refresh |
| `BACKTEST_CHECKPOINT` | `BacktestWorkerRuntime` | `BacktestOrchestrator`, `BacktestEventStore`, monitoring | checkpoint persistence |
| `BACKTEST_ALL_RUNS_COMPLETED` | `BacktestOrchestrator` | monitoring, `PromotionEngine`, `ResearchRuntime` | orchestration complete |
| `BACKTEST_CANCELLED` | `BacktestOrchestrator` / `BacktestWorkerRuntime` | monitoring, runtime observers, `BacktestEventStore` | cancel event |
---
## Event Lineage
1. `ExperimentRuntime` creates an experiment and publishes `EXPERIMENT_CREATED`.
2. `BacktestOrchestrator` creates runs and publishes `RUN_CREATED`.
3. `ResourceScheduler` assigns workers and publishes `WORKER_ASSIGNED`.
4. `BacktestWorkerRuntime` starts and publishes `BACKTEST_WORKER_STARTED`.
5. `HistoricalReplayRuntime` starts and publishes `REPLAY_STARTED`.
6. `ReplayMarketFeed` emits market update events synced to `ReplayClock`.
7. Strategy logic emits `TRADE_GENERATED` events.
8. `BacktestExecutionEngine` produces executed orders and `TRADE_EXECUTED_EVENT`.
9. `OutcomeEvaluator` publishes `PREDICTION_EVALUATED_EVENT`.
10. `OutcomeManager` publishes `OUTCOME_RESOLVED_EVENT`.
11. `AnalyticsManager` publishes `ANALYTICS_UPDATED_EVENT`.
12. `ExperimentRuntime` or `BacktestOrchestrator` closes the run and publishes `RUN_COMPLETED` / `EXPERIMENT_COMPLETED`.
---
## Replay Lifecycle
- Replays start with `REPLAY_STARTED`.
- `ReplayClock` governs time progression.
- `ReplayMarketFeed` emits feed updates aligned to `ReplayClock`.
- `BACKTEST_REPLAY_POSITION` events persist replay state.
- `BacktestWorkerRuntime` checkpoints progress with `BACKTEST_CHECKPOINT`.
- Replays end with `BACKTEST_REPLAY_FINISHED` and `RUN_COMPLETED`.
---
## Event Ordering Guarantees
- Event ordering is enforced per run and per worker.
- `ReplayClock` ensures chronological ordering of market feed events.
- Execution and outcome events follow the strategy-to-trade-to-outcome sequence.
- EventStore persistence preserves the exact run sequence for replay.
- Recovered runs replay events in the same order as originally emitted.
---
## Recovery Behavior
- `BacktestWorkerRuntime` can resume from the last `BACKTEST_CHECKPOINT`.
- The event store reconstructs run history from persisted events.
- `BacktestOrchestrator` can reassign workers after failure using the last checkpoint and event state.
- Cancelled runs are marked by `BACKTEST_CANCELLED` and can be restarted only if replay state is intact.
---
## Certification Requirements
- Deterministic replay
- Dataset reproducibility
- Strategy reproducibility
- Replay latency
- Worker isolation
- Event ordering
- EventStore consistency
- Repository consistency
- Strategy sandbox isolation
- Experiment reproducibility
- Promotion reproducibility
