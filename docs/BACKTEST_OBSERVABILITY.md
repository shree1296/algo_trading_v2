# Backtest Observability
## Purpose
Define the observability model for the distributed backtesting subsystem, including metrics, events, and runtime health signals.
---
## Observability Goals
- surface replay performance and lag
- monitor worker capacity and health
- measure execution throughput and latency
- track learning, pattern, and outcome processing
- monitor repository persistence and checkpoint latency
- expose guardrails for scale and recovery
---
## Replay Metrics
- `backtest_replay_lag_ms`: time difference between the target replay timestamp and actual delivery timestamp
- `backtest_replay_throughput_events_sec`: rate of replay events emitted per second
- `backtest_replay_event_rate`: total events emitted by `ReplayMarketFeed`
- `backtest_replay_error_count`: replay event failures and malformed feed entries
- `backtest_replay_position_age_ms`: age of the latest persisted replay position
- `backtest_replay_backpressure_ratio`: percentage of time replay delivery is delayed due to downstream saturation
---
## Worker Metrics
- `backtest_workers_active_count`: number of active worker runtimes
- `backtest_worker_queue_depth`: queued partitions waiting for worker assignment
- `backtest_worker_checkpoint_frequency`: checkpoints per worker per minute
- `backtest_worker_failure_rate`: failures per worker per hour
- `backtest_worker_restart_count`: number of worker recoveries or restarts
- `backtest_worker_cpu_usage_pct`: average CPU usage per active worker
- `backtest_worker_memory_usage_bytes`: average memory used per active worker
---
## Execution Metrics
- `backtest_trades_per_second`: executed trades per second across the subsystem
- `backtest_fills_per_second`: fills recorded per second
- `backtest_execution_latency_ms`: time from market event arrival to execution decision completion
- `backtest_trader_decision_latency_ms`: strategy decision latency inside the sandbox
- `backtest_execution_error_count`: number of execution engine errors
- `backtest_order_simulation_latency_ms`: time to simulate a broker fill
---
## Learning Metrics
- `backtest_patterns_discovered_count`: number of new patterns discovered from backtest outcomes
- `backtest_outcomes_evaluated_count`: outcome evaluations completed per minute
- `backtest_insights_generated_count`: insights produced by the learning runtime
- `backtest_promotion_candidates_count`: number of strategies flagged for promotion
- `backtest_explainability_reports_count`: number of explainability outputs generated
---
## Repository Metrics
- `backtest_repository_persistence_latency_ms`: time to persist backtest records
- `backtest_checkpoint_latency_ms`: time to write a checkpoint to durable storage
- `backtest_repository_error_count`: repository persistence and query errors
- `backtest_event_store_write_latency_ms`: event store write time
- `backtest_event_store_read_latency_ms`: event store read time for recovery and projections
---
## Operational Signals
- `backtest_system_health_status`: aggregated health status for the backtest subsystem
- `backtest_run_progress_percent`: overall percentage complete for active runs
- `backtest_experiment_progress_percent`: overall percentage complete for active experiments
- `backtest_capacity_utilization_pct`: percentage of scheduler capacity in use
- `backtest_queue_saturation_pct`: queue saturation percentage for pending work
---
## Observability Integration
- Every runtime component must emit lifecycle events and health metadata.
- Metrics must be correlated by `run_id`, `experiment_id`, and `worker_id` when applicable.
- Log statements must include correlation IDs and runtime identity.
- Alerts should trigger on checkpoint timeouts, replay lag, worker failure spikes, repository persistence errors, and security violations.
- Dashboards should show replay lag, worker utilization, active run counts, checkpoint success rate, and repository latency.
---
## Notes
- Observability is broader than event publication; it includes metrics, logs, and health signals.
- The event bus is the primary runtime telemetry channel, but metrics and logs provide performance and reliability visibility.
- Observability should support both operational monitoring and post-failure root cause analysis.
---
