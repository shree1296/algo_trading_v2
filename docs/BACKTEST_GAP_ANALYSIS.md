# Backtesting Gap Analysis
## Purpose
Identify the functional, architectural, and ownership gaps that currently prevent `backend_v2/api/backtest_router.py` from being a production-grade historical simulation runtime.
---
## Current State
- `backtest_router.py` is a mock implementation with fabricated trade, equity, metrics, risk, and insight payloads.
- The backtest API is currently isolated from `backend_v2` runtime services and does not publish or consume event bus events beyond its own in-memory state.
- Existing runtime owners for outcomes, analytics, patterns, and learning are not engaged by the backtest path.
- The frontend contract is present, but the payloads are synthetic and not derived from the shared AI platform.
---
## Gap Categories
### 1. Distributed Orchestration
- Gap: there is no orchestration layer for many concurrent backtest runs.
- Impact: the system cannot support institutional-scale parallelism across strategies, symbols, expiries, and multi-year history.
- Remediation: introduce `BacktestOrchestrator` and `BacktestWorkerRuntime` to handle scheduling, worker pools, checkpointing, cancellation, and progress aggregation.

### 2. Runtime Integration
- Gap: no backtest runtime exists in `core/lifecycle.py` or lifecycle startup.
- Impact: backtest cannot share the same event-driven runtime lifecycle that live trading uses.
- Remediation: register a distributed backtest runtime subsystem in `LifecycleManager.bootstrap()` and application startup.

### 3. Replay Runtime
- Gap: the current design reads bars directly inside the backtest manager and skips a live-data replay layer.
- Impact: engines do not receive live-like replay data, reducing determinism and making historical runs diverge from production runtime behavior.
- Remediation: introduce `HistoricalReplayRuntime` with tick/candle/option chain/PCR/Greeks/OI replay and timestamp synchronization.

### 4. Execution Engine Parity
- Gap: the current plan bypasses the live decision pipeline by jumping directly to `OutcomeEvaluator`.
- Impact: backtest results would not reflect the same scanner, probability, brain, risk, and allocation logic used in production.
- Remediation: add `BacktestExecutionEngine` that mirrors the live pipeline from features through broker simulation.

### 5. Projection / API Shaping
- Gap: `backtest_router.py` contains business logic for generating mock payloads instead of delegating to projection services.
- Impact: contract shaping is not owned by a projection service, which violates the architecture of other pages.
- Remediation: create a `BacktestProjectionService` that maps runtime state into API DTOs, keeping the router thin.

### 6. Historical Data Provider
- Gap: there is no configured provider for OHLC or option metrics used in historical evaluation.
- Impact: the evaluator cannot compute real trade outcomes without a market data source.
- Remediation: define and wire a `MarketDataProvider` implementation suitable for historical backtesting, and optionally an `OptionMetricsProvider` if option metrics are needed.

### 7. Backtest Lifecycle Metadata
- Gap: run progress, status, and completion are not currently published or observable as runtime events.
- Impact: the status page cannot be updated via runtime events, and progress must be polled from ephemeral state.
- Remediation: add `BACKTEST_RUN_STARTED_EVENT`, `BACKTEST_RUN_PROGRESS_EVENT`, `BACKTEST_RUN_COMPLETED_EVENT` for service observability.

### 8. UI Contract Preservation
- Gap: the backend can change the semantics of `/summary`, `/trades`, `/equity`, `/metrics`, `/risk`, `/insights` if not carefully aligned with the current UI.
- Impact: the Backtest page may break if the frontend expects the existing contract format.
- Remediation: keep endpoint signatures and fields stable while replacing synthetic content with authoritative runtime-derived data.

### 9. Testing & Validation
- Gap: no end-to-end tests exist for backtest runtime event propagation or shared pipeline consumption.
- Impact: runtime integration could regress without detection.
- Remediation: add tests for backtest route → event bus → outcome persistence → analytics update → projection contract.
---
## Gap Severity Matrix
| Gap | Severity | Recommended Priority |
|---|---|---|
| Distributed Orchestration | Critical | P0 |
| Runtime Integration | High | P0 |
| Replay Runtime | High | P0 |
| Execution Engine Parity | High | P0 |
| Persistence & Provenance | High | P0 |
| AI Pipeline Ownership | High | P0 |
| Strategy Benchmarking | Medium | P1 |
| Runtime Event Topology | Medium | P1 |
| Testing & Validation | High | P0 |
---
## Root Cause Summary
The backtest API was implemented as a standalone research lab endpoint rather than as a historical ingestion path into the shared event-driven runtime. The primary architectural gap is that the current implementation bypasses the established runtime owners and instead fabricates payloads inside the router.

That means the fix is not to add another backtest-specific analytics engine, but to make backtesting use the existing outcome evaluation and analytics pipeline as the canonical result engine.
---
## Minimal Viable Fix
1. Keep the existing `/api/v2/backtest` contract.
2. Replace route-local mock data with runtime-backed projection services.
3. Add a backtest runtime driver that injects canonical events into the existing event bus.
4. Persist backtest run metadata and outcome payloads via existing repositories.
5. Validate by verifying `OUTCOME_RESOLVED_EVENT` and `ANALYTICS_UPDATED_EVENT` are published for a historical backtest run.
---
## Preferred Production Architecture
- `BacktestSimulationManager` orchestrates run lifecycle and publishes backtest progress events.
- `HistoricalMarketDataProvider` supplies bar data for `OutcomeEvaluator`.
- `OutcomeEvaluator` computes outcomes from predictions and price history.
- `OutcomeManager` publishes `OUTCOME_RESOLVED_EVENT` on resolved predictions.
- `AnalyticsManager` computes performance metrics from persisted outcomes.
- `BacktestProjectionService` answers API queries using persisted run state, outcomes, and analytics.
- Existing AI platform layers (patterns, learning, explainability, research) consume backtest-generated outcomes naturally.
