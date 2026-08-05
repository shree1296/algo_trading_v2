# Backtest Resource Limits
## Purpose
Document the resource limits every backtest run must declare and enforce. These limits are enforced by the scheduler, orchestrator, and runtime components.
---
## Run-Level Limits
Every run must define the following limits:
- `max_memory: int` — maximum RAM usage allowed for the run
- `max_cpu_time: int` — maximum CPU time in milliseconds
- `max_runtime: int` — maximum wall-clock runtime in milliseconds
- `max_trades: int` — maximum number of simulated trades allowed
- `max_events: int` — maximum number of backtest events emitted
- `max_workers: int` — maximum worker count allowed for the run
- `max_checkpoints: int` — maximum number of checkpoints allowed
- `max_replay_lag_ms: int` — maximum acceptable replay lag
- `max_worker_restarts: int` — maximum worker recovery attempts
- `max_data_load_size: int` — maximum historical dataset volume per run
---
## Enforcement Responsibilities
- `ResourceScheduler` enforces `max_memory`, `max_cpu_time`, `max_workers`, and `max_data_load_size`.
- `BacktestOrchestrator` enforces `max_runtime`, `max_trades`, `max_events`, `max_checkpoints`, and `max_worker_restarts`.
- `BacktestWorkerRuntime` enforces worker-local usage against the run-level caps and reports violations.
- `StrategySandboxRuntime` enforces CPU and memory caps for strategy execution.
- `BacktestExecutionEngine` enforces `max_trades` and `max_events` during simulation.
- `HistoricalReplayRuntime` enforces `max_replay_lag_ms` and `max_data_load_size`.
---
## Scheduling Behavior
- The scheduler must reject runs whose requested `max_workers` exceed available capacity.
- Workload admission checks must compare requested limits against available cluster resources.
- If a run’s resource consumption nears its limits, the scheduler must throttle execution or pause the run.
- Exceeding a limit must transition the run to `FAILED` or `PAUSED` according to configured policy.
---
## Reporting and Alerts
- Violations must be published as structured events: `RESOURCE_LIMIT_EXCEEDED`, `WORKER_LIMIT_EXCEEDED`, `CHECKPOINT_LIMIT_EXCEEDED`.
- The projection layer must expose limit status and whether a run was terminated due to limit exhaustion.
- Monitoring dashboards should surface runs near their limits.
---
## Notes
- Resource limits are hard guards for platform stability and should be enforced before soft limits.
- Limits should be configurable per run and experiment, with safe defaults for user-facing submission APIs.
- The scheduler must allow admission control and not permit work that violates declared run limits.
---
