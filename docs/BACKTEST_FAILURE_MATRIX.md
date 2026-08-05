# Backtest Failure Ownership Matrix
## Purpose
Define every backtest failure mode, the owning runtime or service, retry policy, checkpoint behavior, rollback rules, notification path, and recovery event.
---
## Failure Matrix
| Failure Mode | Owner | Retry Policy | Checkpoint Behavior | Rollback | Notification | Recovery Event |
|---|---|---|---|---|---|---|
| Dataset load failure | `DatasetRegistry` | no retry if dataset version missing; retry if transient I/O | no checkpoint; fail before run start | none | `DATASET_LOAD_FAILED` | `DATASET_LOAD_RECOVERED` (manual retry) |
| Replay data failure | `HistoricalReplayRuntime` | retry from last valid checkpoint | preserve last `BACKTEST_REPLAY_POSITION` | resume from checkpoint, not before | `BACKTEST_REPLAY_FAILED` | `BACKTEST_REPLAY_RECOVERED` |
| Replay clock drift | `ReplayClock` | retry by recalibrating clock | checkpoint current clock position | resume from last synced tick | `REPLAY_CLOCK_DRIFT_DETECTED` | `REPLAY_CLOCK_RECOVERED` |
| Worker startup failure | `BacktestWorkerRuntime` | retry worker initialization once | checkpoint not yet created | restart worker from `CREATED` | `BACKTEST_WORKER_FAILED` | `BACKTEST_WORKER_RESTARTED` |
| Worker execution failure | `BacktestWorkerRuntime` | retry from last checkpoint if stateful | checkpoint saved before failure if possible | resume from checkpoint | `BACKTEST_WORKER_FAILED` | `BACKTEST_WORKER_RECOVERED` |
| Orchestrator failure | `BacktestOrchestrator` | restart orchestrator with persisted state | global orchestration checkpoint persisted | reconstruct from `BacktestEventStore` | `BACKTEST_ORCHESTRATOR_FAILED` | `BACKTEST_ORCHESTRATOR_RECOVERED` |
| Strategy execution failure | `StrategySandboxRuntime` | retry strategy load once, otherwise fail run | preserve last valid strategy state if available | resume from last checkpoint or abort run | `STRATEGY_EXECUTION_FAILED` | `STRATEGY_EXECUTION_RECOVERED` |
| Execution engine failure | `BacktestExecutionEngine` | retry simulation step once | preserve last consistent state | replay from last checkpoint | `EXECUTION_ENGINE_FAILED` | `EXECUTION_ENGINE_RECOVERED` |
| Broker simulation failure | `BrokerSimulator` | retry simulation execution once | preserve in-flight order state | replay trade decision path from checkpoint | `BROKER_SIMULATOR_FAILED` | `BROKER_SIMULATOR_RECOVERED` |
| Outcome persistence failure | `BacktestRepository` / `OutcomeRuntime` | retry durable write; if persistent failure then fail run | do not mark checkpoint complete until persist succeeds | no rollback; keep last consistent state | `BACKTEST_REPOSITORY_PERSISTENCE_FAILED` | `BACKTEST_REPOSITORY_RECOVERED` |
| Event store write failure | `BacktestEventStore` | retry write; if repeated then fail run | checkpoint latest persisted event offset | no rollback beyond last committed event | `BACKTEST_EVENT_STORE_FAILED` | `BACKTEST_EVENT_STORE_RECOVERED` |
| Projection read failure | `BacktestProjectionService` | no retry; return unavailable response | not applicable | not applicable | `BACKTEST_PROJECTION_UNAVAILABLE` | `BACKTEST_PROJECTION_AVAILABLE` |
| Authorization / sandbox violation | `StrategySandboxRuntime` / `SecurityModel` | no retry; fail strategy execution | preserve state for audit | abort affected run or strategy | `BACKTEST_SECURITY_VIOLATION` | none (manual review required) |
| Checkpoint write timeout | `BacktestWorkerRuntime` / `BacktestRepository` | retry write within configured timeout | keep last successful checkpoint valid | no rollback beyond last checkpoint | `BACKTEST_CHECKPOINT_TIMEOUT` | `BACKTEST_CHECKPOINT_RECOVERED` |
| Experiment metadata corruption | `ExperimentRuntime` | fail experiment; require manual remediation | preserve raw metadata for audit | abort related runs | `EXPERIMENT_METADATA_ERROR` | manual remediation |
| Promotion decision failure | `PromotionEngine` | retry decision evaluation once | no analytics checkpoint impact | no rollback | `PROMOTION_DECISION_FAILED` | `PROMOTION_ENGINE_RECOVERED` |
---
## Ownership Principles
- `BacktestOrchestrator` owns orchestration and worker assignment failures.
- `BacktestWorkerRuntime` owns local worker execution, checkpointing, and worker lifecycle failures.
- `HistoricalReplayRuntime` owns all replay data and feed delivery failures.
- `ReplayClock` owns timing determinism and drift recovery.
- `StrategySandboxRuntime` owns strategy isolation, execution exceptions, and policy violations.
- `BacktestExecutionEngine` owns trade simulation and execution path failures.
- `BacktestRepository` owns persistence failures for run metadata, checkpoints, and outcome references.
- `BacktestEventStore` owns event durability and replay reconstruction failures.
- `SecurityModel` owns authorization, permissions, and sandbox restriction failures.

## Failure Notification and Recovery Behavior
- All failures must be published as structured events with `run_id`, `experiment_id`, `worker_id`, `failure_type`, `severity`, and `recovery_action`.
- Retry policies must be conservative: avoid blind retries when state is inconsistent.
- Checkpoint-aware failures should preserve the last fully committed checkpoint and use it as the recovery anchor.
- Recoverable failures generate a specific recovery event; unrecoverable failures require manual intervention and remain in `FAILED` state.
- Notification channels include the event bus, monitoring alerts, and the API status projection.

## Recovery Event Examples
- `BACKTEST_REPLAY_RECOVERED`
- `BACKTEST_WORKER_RECOVERED`
- `BACKTEST_ORCHESTRATOR_RECOVERED`
- `EXECUTION_ENGINE_RECOVERED`
- `BACKTEST_EVENT_STORE_RECOVERED`
- `BACKTEST_REPOSITORY_RECOVERED`
- `STRATEGY_EXECUTION_RECOVERED`
- `BACKTEST_CHECKPOINT_RECOVERED`
---
## Retry and Rollback Rules
- Retries are allowed only when the failure is transient and the last checkpoint is valid.
- Rollback is always limited to the last persisted checkpoint or event offset.
- If a failure occurs after checkpointing, the system may resume without rollback.
- If a failure occurs before the first checkpoint, the run may restart only from the initial configuration.
- Authorization and sandbox violations do not get retries; they fail fast and require governance review.
---
