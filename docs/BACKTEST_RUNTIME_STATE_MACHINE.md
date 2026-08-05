# Backtest Runtime State Machine
## Purpose
Define the explicit lifecycle for every backtest runtime component. This document captures allowed transitions, invalid transitions, timeout handling, and recovery behavior for each runtime actor.
---
## Common Lifecycle States
- `CREATED`: Component instance has been allocated but not initialized.
- `INITIALIZING`: Component is starting internal resources, validating configuration, and preparing for runtime.
- `READY`: Initialization is complete and the component is prepared to start execution.
- `RUNNING`: Active execution is in progress.
- `CHECKPOINTING`: The component is persisting state for recovery while pausing or continuing execution.
- `PAUSED`: Execution is suspended, but the component remains available for resume.
- `RESUMING`: The component is returning from a paused state to active execution.
- `COMPLETED`: Execution finished successfully.
- `FAILED`: Execution stopped due to an unrecoverable failure.
- `CANCELLED`: Execution was intentionally cancelled.
- `TERMINATED`: The component has shut down and released resources.
---
## ExperimentRuntime
### States
- `CREATED`
- `INITIALIZING`
- `READY`
- `RUNNING`
- `PAUSED`
- `RESUMING`
- `COMPLETED`
- `FAILED`
- `CANCELLED`
- `TERMINATED`

### Allowed Transitions
- `CREATED` → `INITIALIZING`
- `INITIALIZING` → `READY`
- `READY` → `RUNNING`
- `RUNNING` → `PAUSED`
- `PAUSED` → `RESUMING`
- `RESUMING` → `RUNNING`
- `RUNNING` → `COMPLETED`
- `RUNNING` → `FAILED`
- `RUNNING` → `CANCELLED`
- `PAUSED` → `CANCELLED`
- `READY` → `CANCELLED`
- `COMPLETED` → `TERMINATED`
- `FAILED` → `TERMINATED`
- `CANCELLED` → `TERMINATED`

### Invalid Transitions
- `COMPLETED` → `RUNNING`
- `FAILED` → `RUNNING`
- `CANCELLED` → `RUNNING`
- `INITIALIZING` → `RUNNING` without passing through `READY`

### Timeout Handling
- `INITIALIZING`: If startup exceeds configured initialization timeout, transition to `FAILED` and emit `EXPERIMENT_FAILED`.
- `PAUSED`: If paused longer than allowable pause window for the experiment, emit a warning event and auto-resume or fail based on policy.
- `RUNNING`: If total experiment runtime exceeds `max_runtime`, transition to `CANCELLED` or `FAILED` depending on configured safeguard.

### Recovery Behavior
- On `FAILED`, if experiment state is recoverable and last checkpoint is valid, create a recovery task and transition to `READY` after manual or automated recovery approval.
- On `CANCELLED`, preserve experiment metadata and checkpoint records for audit and optional restart.
---
## BacktestOrchestrator
### States
- `CREATED`
- `INITIALIZING`
- `READY`
- `RUNNING`
- `CHECKPOINTING`
- `PAUSED`
- `RESUMING`
- `COMPLETED`
- `FAILED`
- `CANCELLED`
- `TERMINATED`

### Allowed Transitions
- `CREATED` → `INITIALIZING`
- `INITIALIZING` → `READY`
- `READY` → `RUNNING`
- `RUNNING` → `CHECKPOINTING`
- `CHECKPOINTING` → `RUNNING`
- `RUNNING` → `PAUSED`
- `PAUSED` → `RESUMING`
- `RESUMING` → `RUNNING`
- `RUNNING` → `COMPLETED`
- `RUNNING` → `FAILED`
- `RUNNING` → `CANCELLED`
- `PAUSED` → `CANCELLED`
- `CHECKPOINTING` → `FAILED`
- `COMPLETED` → `TERMINATED`
- `FAILED` → `TERMINATED`
- `CANCELLED` → `TERMINATED`

### Invalid Transitions
- `INITIALIZING` → `COMPLETED`
- `COMPLETED` → `PAUSED`
- `TERMINATED` → any active state
- `CANCELLED` → `RUNNING`

### Timeout Handling
- If `INITIALIZING` exceeds startup timeout, transition to `FAILED` and publish `BACKTEST_ORCHESTRATOR_INIT_FAILED`.
- If `CHECKPOINTING` exceeds checkpoint timeout, preserve the last consistent checkpoint, notify monitoring, and either retry or fail based on configured checkpoint policy.
- If `RUNNING` exceeds maximum orchestration duration configured per experiment, pause all workers and escalate to `FAILED` or `CANCELLED`.

### Recovery Behavior
- If a worker fails, orchestrator enters `CHECKPOINTING` to persist global state and can transition back to `RUNNING` after reassignment.
- On orchestrator `FAILED`, event state and checkpoints remain authoritative so a replacement orchestrator can rebuild run state from `BacktestEventStore` and `BacktestRepository`.
---
## BacktestWorkerRuntime
### States
- `CREATED`
- `INITIALIZING`
- `READY`
- `RUNNING`
- `CHECKPOINTING`
- `PAUSED`
- `RESUMING`
- `COMPLETED`
- `FAILED`
- `CANCELLED`
- `TERMINATED`

### Allowed Transitions
- `CREATED` → `INITIALIZING`
- `INITIALIZING` → `READY`
- `READY` → `RUNNING`
- `RUNNING` → `CHECKPOINTING`
- `CHECKPOINTING` → `RUNNING`
- `RUNNING` → `PAUSED`
- `PAUSED` → `RESUMING`
- `RESUMING` → `RUNNING`
- `RUNNING` → `COMPLETED`
- `RUNNING` → `FAILED`
- `RUNNING` → `CANCELLED`
- `CHECKPOINTING` → `FAILED`
- `FAILED` → `TERMINATED`
- `COMPLETED` → `TERMINATED`

### Invalid Transitions
- `FAILED` → `RUNNING`
- `COMPLETED` → `RUNNING`
- `PAUSED` → `COMPLETED` without resuming first
- `TERMINATED` → any other state

### Timeout Handling
- If `INITIALIZING` exceeds the worker startup window, transition to `FAILED` and publish `BACKTEST_WORKER_FAILED`.
- If `CHECKPOINTING` exceeds checkpoint timeout, keep the worker in `CHECKPOINTING` and notify `BacktestOrchestrator`; do not drop the last known good checkpoint.
- If `RUNNING` exceeds `max_runtime`, emit `BACKTEST_WORKER_FAILED` or `BACKTEST_CANCELLED` after checkpointing, depending on policy.

### Recovery Behavior
- On `FAILED`, worker recovery is allowed only if a valid checkpoint exists and the run has not been cancelled.
- A recovered worker may restart from `READY` using persisted replay position and local state.
- If recovery is impossible, the worker transitions to `TERMINATED` and the orchestrator may assign a new worker.
---
## HistoricalReplayRuntime
### States
- `CREATED`
- `INITIALIZING`
- `READY`
- `RUNNING`
- `CHECKPOINTING`
- `PAUSED`
- `RESUMING`
- `COMPLETED`
- `FAILED`
- `CANCELLED`
- `TERMINATED`

### Allowed Transitions
- `CREATED` → `INITIALIZING`
- `INITIALIZING` → `READY`
- `READY` → `RUNNING`
- `RUNNING` → `CHECKPOINTING`
- `CHECKPOINTING` → `RUNNING`
- `RUNNING` → `PAUSED`
- `PAUSED` → `RESUMING`
- `RESUMING` → `RUNNING`
- `RUNNING` → `COMPLETED`
- `RUNNING` → `FAILED`
- `RUNNING` → `CANCELLED`
- `CHECKPOINTING` → `FAILED`
- `FAILED` → `TERMINATED`

### Invalid Transitions
- `READY` → `COMPLETED`
- `COMPLETED` → `RUNNING`
- `TERMINATED` → active state
- `PAUSED` → `CHECKPOINTING` without a prior `RUNNING`

### Timeout Handling
- If `RUNNING` exceeds replay tolerance for a given time slice, publish `BACKTEST_REPLAY_LATENCY_WARNING` and throttle feed delivery.
- If replay state cannot advance within configured stall detection window, transition to `FAILED` and emit `BACKTEST_REPLAY_FAILED`.
- If `PAUSED` extends beyond a configured maximum pause window, auto-resume or transition to `FAILED` based on replay policy.

### Recovery Behavior
- On `FAILED`, the runtime may recover from the last durable `BACKTEST_REPLAY_POSITION` checkpoint and resume from `READY`.
- If replay data integrity is compromised, the runtime remains `FAILED` and requires operator intervention.
---
## ReplayClock
### States
- `CREATED`
- `INITIALIZING`
- `READY`
- `RUNNING`
- `PAUSED`
- `RESUMING`
- `CHECKPOINTING`
- `COMPLETED`
- `FAILED`
- `CANCELLED`
- `TERMINATED`

### Allowed Transitions
- `CREATED` → `INITIALIZING`
- `INITIALIZING` → `READY`
- `READY` → `RUNNING`
- `RUNNING` → `PAUSED`
- `PAUSED` → `RESUMING`
- `RESUMING` → `RUNNING`
- `RUNNING` → `CHECKPOINTING`
- `CHECKPOINTING` → `RUNNING`
- `RUNNING` → `COMPLETED`
- `RUNNING` → `FAILED`
- `RUNNING` → `CANCELLED`
- `FAILED` → `TERMINATED`

### Invalid Transitions
- `COMPLETED` → `RUNNING`
- `PAUSED` → `COMPLETED` without resuming
- `TERMINATED` → active

### Timeout Handling
- If time advancement falls behind the target replay rate, emit `REPLAY_CLOCK_LAG_WARNING` and throttle workers.
- If pause state persists too long, auto-resume or signal `REPLAY_CLOCK_TIMEOUT` based on policy.
- If clock drift is detected during `RUNNING`, transition to `FAILED` to prevent inconsistent replay.

### Recovery Behavior
- Recovery from `FAILED` requires validation of replay state and can only occur from a persisted clock position.
- `ReplayClock` resumes to `READY` after a successful state restore.
---
## StrategySandboxRuntime
### States
- `CREATED`
- `INITIALIZING`
- `READY`
- `RUNNING`
- `PAUSED`
- `RESUMING`
- `CHECKPOINTING`
- `COMPLETED`
- `FAILED`
- `CANCELLED`
- `TERMINATED`

### Allowed Transitions
- `CREATED` → `INITIALIZING`
- `INITIALIZING` → `READY`
- `READY` → `RUNNING`
- `RUNNING` → `PAUSED`
- `PAUSED` → `RESUMING`
- `RESUMING` → `RUNNING`
- `RUNNING` → `CHECKPOINTING`
- `CHECKPOINTING` → `RUNNING`
- `RUNNING` → `COMPLETED`
- `RUNNING` → `FAILED`
- `RUNNING` → `CANCELLED`
- `FAILED` → `TERMINATED`

### Invalid Transitions
- `FAILED` → `RUNNING`
- `COMPLETED` → `RUNNING`
- `READY` → `COMPLETED` without running

### Timeout Handling
- If strategy execution exceeds its configured time budget, abort execution, transition to `FAILED`, and emit `STRATEGY_SANDBOX_TIMEOUT`.
- If sandbox initialization exceeds policy, transition to `FAILED`.
- If `CHECKPOINTING` of sandbox state exceeds limits, preserve the last consistent state and notify the orchestrator.

### Recovery Behavior
- Strategy failures may be recoverable if caused by transient plugin loading or environment issues; in that case, restart from `READY`.
- If the failure indicates non-deterministic strategy code or a permission breach, remain in `FAILED` and blacklist the strategy version for the current experiment.
---
## BacktestExecutionEngine
### States
- `CREATED`
- `INITIALIZING`
- `READY`
- `RUNNING`
- `CHECKPOINTING`
- `PAUSED`
- `RESUMING`
- `COMPLETED`
- `FAILED`
- `CANCELLED`
- `TERMINATED`

### Allowed Transitions
- `CREATED` → `INITIALIZING`
- `INITIALIZING` → `READY`
- `READY` → `RUNNING`
- `RUNNING` → `CHECKPOINTING`
- `CHECKPOINTING` → `RUNNING`
- `RUNNING` → `PAUSED`
- `PAUSED` → `RESUMING`
- `RESUMING` → `RUNNING`
- `RUNNING` → `COMPLETED`
- `RUNNING` → `FAILED`
- `RUNNING` → `CANCELLED`
- `FAILED` → `TERMINATED`

### Invalid Transitions
- `PAUSED` → `COMPLETED` without a resume path
- `COMPLETED` → `RUNNING`
- `TERMINATED` → active

### Timeout Handling
- If a simulation step exceeds `max_cpu_time`, emit `EXECUTION_ENGINE_TIMEOUT`, checkpoint state, and transition to `FAILED` or `PAUSED` based on policy.
- If the engine is unable to apply replay events within allowed latency, publish `EXECUTION_LATENCY_WARNING` and either slow the replay clock or fail the worker.
- If checkpoint persistence in the engine exceeds limits, preserve the last consistent state and notify the orchestrator.

### Recovery Behavior
- On `FAILED` due to transient execution conditions, recover from the most recent checkpoint and return to `READY`.
- On deterministic failure caused by strategy or data corruption, remain in `FAILED` and require manual review.
- `COMPLETED` and `CANCELLED` always transition to `TERMINATED` once all cleanup is done.
---
## Cross-Component Notes
- All runtimes must publish state transition events to the shared event bus.
- Transitions into `FAILED` must include a failure reason and recovery hints.
- `TERMINATED` is terminal; no further runtime actions occur after termination.
- Checkpoint-aware components may enter `CHECKPOINTING` without leaving `RUNNING` in environments where checkpointing occurs concurrently.
- Any attempt to resume from `FAILED` without a valid checkpoint is invalid.
---
## Recommended Runtime State Events
- `COMPONENT_CREATED`
- `COMPONENT_INITIALIZED`
- `COMPONENT_READY`
- `COMPONENT_STARTED`
- `COMPONENT_CHECKPOINTED`
- `COMPONENT_PAUSED`
- `COMPONENT_RESUMED`
- `COMPONENT_COMPLETED`
- `COMPONENT_FAILED`
- `COMPONENT_CANCELLED`
- `COMPONENT_TERMINATED`
---
## Sequencing Rules
- `ExperimentRuntime` and `BacktestOrchestrator` must reach `READY` before worker runtimes start.
- `BacktestWorkerRuntime` may only start `RUNNING` after `HistoricalReplayRuntime` has signaled `REPLAY_STARTED` and `ReplayClock` is `RUNNING`.
- `StrategySandboxRuntime` and `BacktestExecutionEngine` can transition to `RUNNING` only after component initialization and runtime configuration validation.
- `BacktestExecutionEngine` may enter `CHECKPOINTING` concurrently with `BacktestWorkerRuntime` checkpointing, but global replay consistency must be preserved.
---
