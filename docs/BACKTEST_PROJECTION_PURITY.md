# Backtest Projection Purity
## Purpose
Document the projection-only contract for the backtesting subsystem. Projections must not perform business logic or calculate authoritative values.
---
## Projection Responsibilities
A projection layer may only:
- read runtime state from authoritative owners
- map DTOs and serialize response payloads
- return `UNAVAILABLE` or empty state when authoritative values are absent
- preserve response shapes for API compatibility

A projection layer must not:
- execute analytics calculations
- derive performance metrics from raw trades
- compute risk metrics
- perform strategy learning or explainability inference
- update authoritative runtime state
---
## Authoritative Owners
| Projection Output | Authoritative Owner |
|---|---|
| `get_metrics()` | `AnalyticsManager` / `PerformanceEngine` |
| `get_risk()` | `AnalyticsManager` / `Risk Engine` |
| `get_insights()` | `LearningRuntime` / `PatternManager` / `Explainability Engine` |
| `get_equity()` | `AnalyticsManager` |
| `get_trades()` | `BacktestRepository` / `OutcomeRuntime` |
| `get_status()` | `BacktestOrchestrator` / `BacktestWorkerRuntime` |
| `get_history()` | `BacktestRepository` |
| `get_configuration()` | `BacktestProjectionService` (static config only) |

## Projection Owner
- `BacktestProjectionService` is responsible for:
  - orchestrating DTO assembly
  - selecting authoritative runtime values
  - returning stale/unavailable state when the authoritative owner has not published updated values
  - preserving API response contracts
- It is not responsible for calculating analytics, risk, or insights.
---
## Calculation Ownership
- `AnalyticsManager` computes all performance and risk metrics and writes authoritative summaries to repository or analytics store.
- `PerformanceEngine` computes return, volatility, drawdown, and ratio metrics.
- `Risk Engine` computes value at risk, stress metrics, exposure, and risk-based summaries.
- `Explainability Engine` computes why trades occurred and why decisions changed.
- `LearningRuntime` / `PatternManager` produces insights, patterns, and narrative summaries.
---
## Projection Behavior
- If `AnalyticsManager` has not produced metrics for a run, `get_metrics()` returns `UNAVAILABLE` and an `analytics_pending` flag.
- If `Risk Engine` has not produced risk metrics, `get_risk()` returns `UNAVAILABLE` and a `risk_pending` flag.
- If `LearningRuntime` or `Explainability Engine` has no insights, `get_insights()` returns `UNAVAILABLE` or an empty insights list, not a computed approximation.
- Projection methods may format timestamps, attach run IDs, or enrich with human-readable labels, but they may not transform data beyond DTO mapping.
---
## API Projection Rules
- `BacktestProjectionService` must log the source of each field in API responses.
- Any metric or insight field not available from the authoritative owner must be clearly marked as `unavailable` or omitted according to contract.
- The projection service may combine multiple authoritative outputs, but must never calculate a derived metric that the owners are responsible for.
---
## Approval Criteria
- All backtest projection methods are read-only DTO mappers.
- No calculation logic remains in `BacktestProjectionService`.
- Business logic is owned by the designated runtime services.
- The projection layer remains stable even as the runtime evolves.
---
