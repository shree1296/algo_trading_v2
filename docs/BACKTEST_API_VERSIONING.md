# Backtest API Versioning Strategy
## Purpose
Document how the backtest API evolves safely while preserving backward compatibility, deprecation policies, and version management for schemas, events, and DTOs.
---
## Goals
- preserve existing `/api/v2/backtest` semantics through migration
- support schema evolution without breaking consumers
- enable event-driven replay and debugging across versions
- define clear deprecation and sunset policies
---
## Versioning Layers
### API contract version
- Current base path: `/api/v2/backtest`
- `v2` is the API surface-level major version.
- New major API versions must be introduced only when breaking contract changes are required.
- Minor contract changes may be introduced as additive fields while preserving existing response shapes.

### DTO version
- Each response payload may carry a `dto_version` field when the shape changes materially.
- `dto_version` is incremented for additive and semantic changes that affect consumers.
- Clients should treat unknown `dto_version` values as `legacy` or ignore unsupported fields gracefully.

### Schema version
- Backtest entities such as `RunMetadata`, `PerformanceMetrics`, and `RiskMetrics` carry a `schema_version` field.
- This supports repository migration and projections reading persisted historical schema records.
- `schema_version` should be integer-based and incremented only for non-backward-compatible changes in persisted records.

### Event version
- Every event includes `event_version`.
- `event_version` allows consumers to deserialize event payloads correctly and support replay across event format changes.
- Event versioning must be paired with `event_id` and event semantics.
---
## Versioned Fields
- `dto_version`: identifies response DTO shape version
- `schema_version`: identifies persisted data schema version
- `event_version`: identifies event payload version
- `api_version`: may be returned in metadata for client compatibility diagnostics
---
## Contract Evolution
- Additive fields are safe if they are optional and clients ignore unknown fields.
- Changing an existing field type or semantics requires a new `dto_version` and may require a new API major version if the contract is part of the public API.
- Renaming or removing fields requires deprecation warnings and a migration path.
- New endpoints should be introduced under the existing API version if they are additive.
- Breaking changes should be introduced with a new path such as `/api/v3/backtest`.
---
## Backward Compatibility
- Preserve existing endpoint paths and required fields for all supported API versions.
- Return `400` for invalid requests and `404` for unknown resources; avoid changing semantics of success responses.
- For new fields, use optional values and default to `null` or `unavailable` when not present.
- When deprecating fields, continue returning them until the sunset policy expires.
---
## Deprecation Policy
- Deprecate with advance notice in API documentation and release notes.
- Tag deprecated fields with `deprecated: true` in schema descriptions.
- Maintain deprecated fields for at least one full release cycle or a minimum time window as defined by platform policy.
- Provide replacement fields or endpoints before retiring deprecated contract elements.
- Remove deprecated fields only when the next major API version is introduced.
---
## Event Versioning
- Every event record includes:
  - `event_id`
  - `event_version`
  - `timestamp`
  - `run_id`
  - `experiment_id`
  - `worker_id`
  - `correlation_id`
  - `causation_id`
  - `source_runtime`
- Event payloads may also include `schema_version` for event-specific data structures.
- Consumers must select the correct deserializer using `event_id` + `event_version`.
- Event versioning should be compatible with event replay and debugging tools.
---
## Governance
- All version increments must be recorded in API and event documentation.
- Version metadata must be included in audit logs for every backtest run and event stream.
- Version compatibility tests must be part of the backtest subsystem test suite.
---
## Example Versioning Strategy
1. Preserve `/api/v2/backtest/run` as the runtime entry point.
2. Add new optional response fields in `v2` without breaking existing clients.
3. If field semantics change, increment `dto_version` and document the new behavior.
4. If a breaking contract change is required, create `/api/v3/backtest` and migrate consumers.
5. Keep event payload changes behind `event_version`, not by changing the event name alone.
---
