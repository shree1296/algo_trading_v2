# Backtest Event Versioning
## Purpose
Document structured event metadata requirements for the backtest subsystem. Every event must carry identity, versioning, source, and causal metadata to support deterministic replay and debugging.
---
## Required Event Fields
Every event produced by the backtest subsystem must include the following metadata fields:
- `event_id: str` — unique identifier for the event instance
- `event_version: int` — version of the event payload schema
- `timestamp: datetime` — event creation time in UTC
- `run_id: str` — associated backtest run identifier
- `experiment_id: str | None` — associated experiment identifier when available
- `worker_id: str | None` — worker identifier, if the event is emitted by a worker
- `correlation_id: str | None` — groups related events for end-to-end traceability
- `causation_id: str | None` — references the event that caused this event
- `source_runtime: str` — runtime component that emitted the event

Optional event metadata may include:
- `schema_version: int` — payload schema version for persisted data within the event
- `deployment_id: str` — optional production deployment instance identifier
- `event_type: str` — optional semantic category (e.g. `ORCHESTRATION`, `REPLAY`, `EXECUTION`)
- `severity: str | None` — optional severity classification for failure events
- `metadata: dict[str, Any]`
---
## Event Envelope Contract
Every event should be wrapped in a common envelope structure:
- `header`: metadata fields including `event_id`, `event_version`, `timestamp`, `source_runtime`, `correlation_id`, `causation_id`
- `payload`: event-specific content such as `run_id`, `worker_id`, event-specific attributes
- `envelope_version: int` — version of the envelope schema itself

Example:
```
{
  "envelope_version": 1,
  "header": {
    "event_id": "evt-12345",
    "event_version": 2,
    "timestamp": "2026-08-03T12:00:00Z",
    "source_runtime": "BacktestWorkerRuntime",
    "correlation_id": "corr-abcdef",
    "causation_id": "evt-12344"
  },
  "payload": {
    "run_id": "run-001",
    "experiment_id": "exp-001",
    "worker_id": "worker-01",
    "status": "RUNNING"
  }
}
```
---
## Event Lifecycle Metadata
- `run_id` must be present for any event associated with a backtest execution.
- `experiment_id` should be included whenever the event originates from an experiment context.
- `worker_id` should be included for worker-specific events.
- `correlation_id` must be used to link related events within the same run or experiment.
- `causation_id` must reference the immediate predecessor event when one event directly triggers another.
- `source_runtime` must identify the emitting component, such as `BacktestOrchestrator`, `HistoricalReplayRuntime`, `BacktestWorkerRuntime`, `StrategySandboxRuntime`, `BacktestExecutionEngine`, `OutcomeEvaluator`, or `AnalyticsManager`.
---
## Replay and Debugging Guarantees
- Event ordering is preserved using timestamps and event sequence numbers in the event store.
- Consumers replay events using `event_id` + `event_version` and preserve causal relationships through `causation_id`.
- Events from different runtimes can be correlated using `correlation_id`.
- Event store readers should be able to handle older `event_version` payloads by implementing versioned deserializers.
---
## Versioning Practices
- `event_version` increments when event payload fields are added, removed, or semantically changed in a non-backward-compatible way.
- `schema_version` increments when the payload sub-schema changes in a non-backward-compatible way.
- `envelope_version` increments only if the common event envelope structure changes.
- Event names may remain stable while payload versions evolve.
---
## Observability Integration
- Event metadata should include `source_runtime` for runtime-level tracing.
- Monitoring systems should index `run_id`, `experiment_id`, and `worker_id` for queryability.
- Correlation IDs should be surfaced in logs, metrics, and alerts.
---
