# Backtest Security Model
## Purpose
Document security and governance controls for the distributed backtesting subsystem, including permissions, dataset access, repository authorization, audit logging, and sandbox restrictions.
---
## Security Goals
- ensure only authorized users and services can submit backtests or experiments
- enforce strategy and dataset permissions during execution
- protect persisted data and audit trails
- isolate untrusted strategy code in sandboxes
- log all governance-sensitive actions for audit
---
## Strategy Permissions
- `strategy_read`: view available strategies and metadata
- `strategy_execute`: run a strategy in backtest
- `strategy_promote`: promote strategies for deployment
- `strategy_manage`: register, update, or deprecate strategy definitions
- `strategy_audit`: view strategy execution history and explainability outputs

### Enforcement
- `StrategyRegistry` validates permissions on strategy selection.
- `BacktestOrchestrator` rejects runs for strategies without `strategy_execute`.
- Promotion actions require `strategy_promote` and optionally `strategy_manage`.
---
## Experiment Permissions
- `experiment_create`: create or schedule experiments
- `experiment_read`: view experiment metadata and results
- `experiment_modify`: update experiment parameters before start
- `experiment_cancel`: cancel running experiments
- `experiment_manage`: archive or delete experiment records

### Enforcement
- `ExperimentRuntime` enforces experiment-level permissions before execution.
- `BacktestProjectionService` filters experiment visibility based on permission.
- Audit logs record who created, modified, or cancelled experiments.
---
## Dataset Access
- `dataset_read`: access historical datasets for backtesting
- `dataset_manage`: register or update dataset versions
- `dataset_audit`: view dataset provenance and usage

### Enforcement
- `DatasetRegistry` verifies dataset permissions for each backtest request.
- Access to restricted datasets requires explicit authorization.
- Dataset versions are associated with provenance metadata and access control rules.
- Replay runtime refuses to load datasets when authorization is absent.
---
## Repository Authorization
- `run_metadata_read`: read run metadata
- `checkpoint_read`: read checkpoint state for recovery
- `trade_read`: read executed trade ledger
- `equity_read`: read equity curves
- `metrics_read`: read performance metrics
- `risk_read`: read risk metrics
- `promotion_history_read`: read promotion history
- `repository_write`: persist new run data, checkpoints, and outcomes

### Enforcement
- `BacktestRepository` validates repository-level access before reads and writes.
- Sensitive fields may be redacted in projection responses for unauthorized users.
- Service-to-service access is controlled by internal platform identity and trust policies.
---
## Audit Logging
- Every backtest action must be logged with:
  - `actor_id`
  - `actor_type` (`user`, `service`, `system`)
  - `action_type`
  - `resource_type`
  - `resource_id`
  - `timestamp`
  - `run_id` / `experiment_id` / `worker_id`
  - `outcome` (`success`, `failure`, `denied`)
  - `details`
- Audit logs must capture:
  - backtest submission
  - experiment creation and modification
  - strategy selection and promotion
  - dataset access
  - checkpoint creation and recovery
  - cancellation and termination
  - sandbox violations and security exceptions

### Governance
- Audit logs are immutable and retained per policy.
- Security incidents must generate alerts and create governance tickets.
- Periodic review of audit logs should be part of backtest governance.
---
## Sandbox Restrictions
- Strategies run in `StrategySandboxRuntime` with strict isolation.
- Sandbox restrictions include:
  - no external network access
  - no file system writes outside approved directories
  - CPU and memory caps per strategy execution
  - timeouts for evaluation execution
  - restricted library imports and allowed dependencies
  - runtime policy enforcement for disallowed operations
- Sandbox failures are logged as security incidents and may fail the associated run.

### Enforcement
- `StrategySandboxRuntime` enforces sandbox policies at load time and runtime.
- Any sandbox restriction breach is published as `BACKTEST_SECURITY_VIOLATION`.
- The sandbox should support configurable security profiles for trusted and untrusted strategies.
---
## Governance Controls
- Strategy promotion requires both performance evidence and governance approval.
- Experiment runs on regulated datasets must require explicit dataset authorization.
- Audit trails must link backtest results to specific strategy versions and dataset versions.
- Repository changes (schema updates, data retention) must be reviewed through governance workflows.
---
## Notes
- Security and governance are first-class requirements for backtesting as an institutional platform.
- The security model applies across runtime, repository, projection, and strategy execution boundaries.
- No runtime component is allowed to bypass permission checks or audit logging.
---
