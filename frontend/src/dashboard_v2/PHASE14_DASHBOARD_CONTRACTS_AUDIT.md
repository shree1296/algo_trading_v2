# Phase 14 — Dashboard Contracts Audit (Enterprise Review)

> **Date:** 2025-01-XX  
> **Scope:** All TypeScript interfaces/types consumed by Dashboard V2, compared against backend API responses (FastAPI endpoints, WebSocket events)  
> **Methodology:** Static comparison of frontend TypeScript contracts vs backend Python response payloads. No runtime packet capture.  

---

## Table of Contents

1. [Contract Inventory](#1-contract-inventory)
2. [Backend ↔ Frontend Alignment](#2-backend--frontend-alignment)
3. [Optional vs Required Fields](#3-optional-vs-required-fields)
4. [Nullable Field Audit](#4-nullable-field-audit)
5. [Legacy / Deprecated Fields](#5-legacy--deprecated-fields)
6. [Duplicate Fields](#6-duplicate-fields)
7. [Naming Consistency](#7-naming-consistency)
8. [Type Safety](#8-type-safety)
9. [Shared Models](#9-shared-models)
10. [Contract Size](#10-contract-size)
11. [Derived Fields](#11-derived-fields)
12. [API Evolution](#12-api-evolution)
13. [Contract Usage](#13-contract-usage)
14. [Serialization](#14-serialization)
15. [Frontend Consumption](#15-frontend-consumption)
16. [Contract Matrix](#contract-matrix)
17. [Property Cleanup Matrix](#property-cleanup-matrix)
18. [Shared Contract Opportunities](#shared-contract-opportunities)
19. [API Compatibility Risk](#api-compatibility-risk)
20. [Final Classification](#final-classification)

---

## 1. Contract Inventory

### REST API Contracts

| # | Contract | Frontend File | Backend Endpoint | Backend Producer | Used By |
|---|---|---|---|---|---|
| C1 | `MarketStatusPayload` | `dashboard_v2/Types/Market.ts` | `GET /api/v1/dashboard/header` | `dashboard_header_service.get_dashboard_header()` + `DashboardHeaderResponse` | `useDashboard()`, `Header` |
| C2 | `CurrentDecisionPayload` | `dashboard_v2/Types/currentDecision.ts` | `GET /api/v1/scanner/current-decision` | `current_decision_service.get_current()` | `useCurrentDecision()`, `CurrentDecisionCard` |
| C3 | `AnalyticsPayload` | `dashboard_v2/Types/analytics.ts` | `GET /api/v1/dashboard/analytics` | `AnalyticsResponse` (Pydantic) | `useAnalytics()`, `WinningEdgeCard` |
| C4 | `DashboardBrokerConnectionStatus` | `dashboard_v2/Services/dashboardApi.ts` | `GET /api/v1/broker/connection-status` | `broker_connection_status()` | `useBrokerStatus()`, `BrokerConnectionCard` |
| C5 | `PortfolioResponse` | `dashboard_v2/Types/portfolio.ts` | `GET /api/v2/portfolio` | `portfolio_router.py` (compound) | `usePortfolio()`, `PortfolioCard`, `RecentTrades` |
| C6 | `OptionChainResponse` | `dashboard_v2/Hooks/useOptionChain.ts` | `GET /api/v1/market/nifty-option-chain` and `.../banknifty-option-chain` | `option_chain_router.py` + `option_chain_mapper.py` | `useOptionChain()`, `OptionChainTable` |

### WebSocket Event Contracts

| # | Contract | Frontend File | Backend Producer | Used By |
|---|---|---|---|---|
| C7 | `BotLogEvent` | `dashboard_v2/Hooks/useTradingCockpitStream.ts` (private type) | `BotLogService._normalize_event()` | `useTradingCockpitStream()`, all derived functions |
| C8 | `ScannerCandidate` | `dashboard_v2/Hooks/useTradingCockpitStream.ts` (private type) | Derived by `candidateFromEvent()` from BotLog events | `useTradingCockpitStream()` |
| C9 | `ExecutionLogItem` | `dashboard_v2/Hooks/useTradingCockpitStream.ts` (exported type) | Derived by `logItemFromEvent()` from BotLog events | `BotLog`, `Latency`, `RecentTrades` |
| C10 | `TradeJourney` | `dashboard_v2/Hooks/useTradingCockpitStream.ts` (exported type) | Derived by `deriveTrades()` from ExecutionLogItems | `RecentTrades` |
| C11 | `ScannerStage` | `dashboard_v2/Hooks/useTradingCockpitStream.ts` (private type) | Derived by `deriveScannerStages()` from BotLog events | `useTradingCockpitStream()` |
| C12 | `TradingCockpitSnapshot` | `dashboard_v2/Hooks/useTradingCockpitStream.ts` (private type) | Derived by `useTradingCockpitSource()` | `TradingCockpitProvider`, consumers of `useTradingCockpitStream()` |

### Shared Infrastructure Contracts

| # | Contract | Frontend File | Backend Producer | Used By |
|---|---|---|---|---|
| C13 | `MarketTick` | `shared/types/feed.ts` | `IndexWebSocketHandler` (WS) | `MarketStreamProvider`, `useMarketStream()` |
| C14 | `MarketAnalytics` | `shared/types/feed.ts` | `IndexWebSocketHandler` (WS) | `MarketStreamProvider`, `useMarketStreamAnalytics()` |
| C15 | `OptionChainSnapshot` | `shared/types/feed.ts` | `IndexWebSocketHandler` / `OptionChainWebSocketHandler` (WS) | `MarketStreamProvider`, `useMarketStreamOptionChain()` |
| C16 | `MarketStreamHealth` | `shared/types/feed.ts` | Derived by `MarketStreamProvider` | `useMarketStreamConnection()` |
| C17 | `FeedMessage` | `shared/types/feed.ts` | `IndexWebSocketHandler` (WS) | `MarketStreamProvider` (internal) |
| C18 | `Instrument` | `shared/types/instrument.ts` | N/A (static registry) | `MarketStreamProvider`, potential future use |
| C19 | `WidgetState` | `shared/types/widget-state.ts` | Derived by `deriveWidgetState()` | N/A (defined but not imported in Dashboard V2) |
| C20 | `WidgetPayload<T>` | `shared/types/widget-state.ts` | N/A (wrapper pattern) | N/A (defined but not used) |

### Mismatch Summary (Pre-Flight)

| Contract | Aligned? | Issues |
|---|---|---|
| `MarketStatusPayload` | ❌ | Missing 6+ backend fields; naming mismatches; `data_status` partial |
| `CurrentDecisionPayload` | ✅ | Well-aligned; backend produces all expected fields |
| `AnalyticsPayload` | ❌ | `AnalyticsResponse` returns optional fields frontend doesn't declare |
| `DashboardBrokerConnectionStatus` | ✅ | Defined alongside API function; exact match |
| `PortfolioResponse` | ❌ | Frontend expects `/api/v2/portfolio` but backend has no such endpoint — uses separate endpoints |
| `OptionChainResponse` | ✅ | Matches `option_chain_mapper.map_snapshot_to_current_response()` output |

---

## 2. Backend ↔ Frontend Alignment

### C1: `MarketStatusPayload` vs Backend `dashboard_header_service.get_dashboard_header()`

| Field | Frontend `MarketStatusPayload` | Backend `get_dashboard_header()` | Status |
|---|---|---|---|
| `capital` | `number \| null` optional | `Optional[float]` in model, `Any` in service | ✅ Aligned |
| `dailyPnL` | `number \| null` optional | `Optional[float]` in model, `Any` in service | 🟡 Naming case: backend uses `dailyPnL` consistently |
| `availableMargin` | `number \| null` optional | `Optional[float]` in model | ✅ Aligned |
| `marketStatus` | `string` required | `marketStatus: str` | ✅ Aligned |
| `nifty` | `number \| null` optional | `Optional[float]` | ✅ Aligned |
| `bankNifty` | `number \| null` optional | `Optional[float]` | ✅ Aligned |
| `sensex` | `number \| null` optional | `Optional[float]` | ✅ Aligned |
| `finNifty` | `number \| null` optional | `finnifty: Optional[float]` (lowercase n) | ❌ **NAMING MISMATCH**: backend field is `finnifty`, frontend expects `finNifty` |
| `indiaVix` | `number \| null` optional | ❌ **MISSING** from backend | ❌ Frontend expects field not produced by backend |
| `currentTime` | `string` required | `currentTime: str` | ✅ Aligned |
| `aiVersion` | `string \| null` optional | `Optional[str]` | ✅ Aligned |
| `brokerStatus` | `string \| null` optional | `Optional[str]` | ✅ Aligned |
| `latencyMs` | `number \| null` optional | `latencyMs: int` (required int) | 🟡 Backend always returns int, frontend allows null |
| `data_status` | object with partial fields | backend returns full `DataStatus` model | ❌ Frontend `MarketStatusPayload` doesn't declare `data_source`, `feed_status` inside `data_status` |

**Backend fields NOT in frontend contract:**

| Backend Field | Type | Notes |
|---|---|---|
| `midcpnifty` | `Optional[float]` | New index, frontend may want it |
| `bankex` | `Optional[float]` | New index, frontend may want it |
| `feed_status` | `str` | Data freshness indicator |
| `data_source` | `str` | Source of quote data |
| `quote_timestamp` | `Optional[str]` | When quote was last updated |
| `market_open` | `bool` | Market state flag |
| `pipeline` | `DashboardPipeline` | End-to-end latency breakdown |

### C2: `CurrentDecisionPayload` vs Backend `current_decision_service.get_current()`

| Field | Frontend | Backend | Status |
|---|---|---|---|
| `state` | `string` required | `state: str` | ✅ Aligned |
| `action` | `string` required | `action: str` | ✅ Aligned |
| `symbol` | `string` required | `symbol: str` | ✅ Aligned |
| `probability` | `number \| null` | `float \| None` | ✅ Aligned |
| `confidence` | `number \| null` | `float \| None` | ✅ Aligned |
| `risk` | `string` | `risk: str` | ✅ Aligned |
| `adaptive` | `string` | `adaptive: str` | ✅ Aligned |
| `executionStatus` | `string` | `executionStatus: str` | ✅ Aligned |
| `executionBadge` | `string` | `executionBadge: str` | ✅ Aligned |
| `institutionalReasons` | `InstitutionalReason[]` | `list[dict[str, Any]]` | ✅ Aligned |
| `marketStatus` | `string` | `marketStatus: str` | ✅ Aligned |
| `signalTimestamp` | `string \| null` | `str \| None` | ✅ Aligned |
| `signalId` | `string \| null` | `str \| None` | ✅ Aligned |
| `rejectedBy` | `string \| null` | `str \| None` | ✅ Aligned |
| `rejectionReason` | `string \| null` | `str \| None` | ✅ Aligned |
| `rejectionRule` | `string \| null` | `str \| None` | ✅ Aligned |
| `traceId` | `string \| null` | `str \| None` | ✅ Aligned |
| `latencyMs` | `number` optional | Not in backend response | 🟡 Frontend-only field |
| `decisionAgeMs` | `number` optional | Backend returns `decisionAgeMs` | ✅ Aligned |
| `lastUpdated` | `string` optional | Backend returns `lastUpdated` | ✅ Aligned |
| `instrument` | `Instrument` optional | Backend returns `instrument` | ✅ Aligned |

**Backend fields NOT in frontend contract:**
| Backend Field | Notes |
|---|---|
| `stateAgeMs` | Computed by backend, not consumed by frontend — ✅ acceptable omission |

### C3: `AnalyticsPayload` vs Backend `AnalyticsResponse`

| Field | Frontend `AnalyticsPayload` | Backend `AnalyticsResponse` | Status |
|---|---|---|---|
| `netPnL` | `number` required | `netPnL: float` | ✅ Aligned |
| `winRate` | `number` required | `winRate: float` | ✅ Aligned |
| `winningTrades` | `number` required | `winningTrades: Optional[int]` | 🟡 Frontend says required, backend says optional |
| `avgWin` | `number` required | `avgWin: float` | ✅ Aligned |
| `avgLoss` | `number` required | `avgLoss: float` | ✅ Aligned |
| `sharpe` | `number` required | `sharpe: float` | ✅ Aligned |
| `drawdown` | `number` required | `drawdown: float` | ✅ Aligned |
| `equityCurve` | `number[]` required | `equityCurve: List[float]` | ✅ Aligned |

**Backend fields NOT in frontend contract:**
| Backend Field | Notes |
|---|---|
| `analytics` | Optional dict — possibly unused |
| `unavailable` | Optional dict for degraded state — frontend doesn't handle |

### C4: `DashboardBrokerConnectionStatus` — Inline in `dashboardApi.ts`

The frontend contract is defined right next to the API function that calls the backend endpoint. This is the **best-practice pattern** and both are **perfectly aligned**.

| Field | Frontend | Backend | Status |
|---|---|---|---|
| `broker.connected` | `boolean` | `bool` | ✅ |
| `broker.status` | `string` | `str` | ✅ |
| `broker.provider` | `string` | `"zerodha"` | ✅ |
| `session.valid` | `boolean` | `bool` | ✅ |
| `session.expires_at` | `string` optional | `str \| None` | ✅ |
| `session.remaining_seconds` | `number` optional | `int \| None` | ✅ |
| `funds.available` | `number \| null` | `float \| None` | ✅ |
| `funds.used` | `number \| null` | `float \| None` | ✅ |
| `funds.total` | `number \| null` | `float \| None` | ✅ |
| `positions.open_count` | `number` | `int` | ✅ |
| `positions.items` | array of `{symbol, quantity, entry_price, average_price, pnl, product}` | same | ✅ |
| `orders.today_count` | `number` | `int` | ✅ |
| `orders.pending_count` | `number` | `int` | ✅ |
| `orders.rejected_count` | `number` | `int` | ✅ |
| `orders.items.today` | array | array | ✅ |
| `orders.items.pending` | array | array | ✅ |
| `orders.items.rejected` | array with `rejection_reason` | same | ✅ |
| `performance.average_fill_time_ms` | `number \| null` | `float \| None` | ✅ |
| `performance.last_api_latency_ms` | `number \| null` | `float \| None` | ✅ |
| `performance.last_api_time` | `string \| null` | `str \| None` | ✅ |
| `errors.last_error` | `string \| null` | `str \| None` | ✅ |
| `errors.last_error_time` | `string \| null` | `str \| None` | ✅ |
| `timestamp` | `string` | `str` (ISO datetime) | ✅ |

**Backend fields NOT in frontend contract:**
| Backend Field | Notes |
|---|---|
| `protection.circuit_breaker` | New field for circuit breaker metrics |
| `protection.rate_limiter` | New field for rate limiter metrics |

### C5: `PortfolioResponse` vs Backend

The frontend contract `PortfolioResponse` expects `GET /api/v2/portfolio` to return:
```typescript
interface PortfolioResponse {
  summary: PortfolioSummary;  // {equity, cash, dailyPnl, totalPnl, ...}
  positions: PortfolioPosition[];
  timestamp: string;
}
```

However the backend `portfolio_router.py` does **NOT** have a single `GET /portfolio` endpoint that returns this combined shape. Instead, it has separate endpoints:
- `GET /portfolio/summary` — returns different field names (`portfolioValue`, `todayPnl`, etc.)
- `GET /portfolio/open-positions` — returns `positions` array with different field names (`direction`, `averageEntry`, `unrealizedPnl`)
- `GET /portfolio/profit-loss` — returns P&L breakdown
- etc.

**🔴 Finding: The frontend's `PortfolioResponse` contract does not match any single backend endpoint.** The frontend calls `GET /api/v2/portfolio`, but the backend has no such route. The existing `/api/v2/portfolio` route may exist in a different version of the backend or may have been removed during refactoring.

| Frontend Field | Backend Match | Status |
|---|---|---|
| `summary.equity` | Backend uses `capital` in `/portfolio/summary` | ❌ |
| `summary.cash` | Backend uses `availableCapital` in `/portfolio/summary` | ❌ |
| `summary.dailyPnl` | Backend uses `todayPnl` in `/portfolio/summary` | ❌ |
| `summary.exposure` | Backend uses `usedMargin` in `/portfolio/summary` | ❌ |
| `summary.riskUtilization` | Backend returns `riskUtilization` | ✅ |
| `summary.openPositions` | Backend returns `openPositions` | ✅ |
| `positions[].symbol` | Backend uses `symbol` | ✅ |
| `positions[].entryPrice` | Backend uses `averageEntry` | ❌ |
| `positions[].currentPrice` | Backend uses `currentPrice` | ✅ |
| `positions[].pnl` | Backend uses `unrealizedPnl` | ❌ |

### C6: `OptionChainResponse` vs Backend

The frontend contract in `useOptionChain.ts` aligns with the backend `option_chain_mapper.map_snapshot_to_current_response()`.

| Field | Frontend | Backend | Status |
|---|---|---|---|
| `symbol` | `string` | ✅ | ✅ |
| `expiry` | `string \| null` | ✅ | ✅ |
| `spot` | `number` | ✅ | ✅ |
| `atm` | `number` | ✅ | ✅ |
| `chain` | `OptionChainRow[]` | matches | ✅ |
| `pcr` | `number \| null` | ✅ | ✅ |
| `pcr_sentiment` | `string \| null` | ✅ | ✅ |
| `max_pain` | `number \| null` | ✅ | ✅ |
| `flow_bias` | `string \| null` | ✅ | ✅ |
| `gamma_zones` | `unknown[]` | ✅ | ✅ |
| `strike_interval` | `number \| null` | ✅ | ✅ |
| `n_strikes` | `number` | ✅ | ✅ |
| `chain_quality` | `Record<string, unknown>` | ✅ | ✅ |

**Backend field NOT in frontend contract:**
| Field | Notes |
|---|---|
| `_has_data` | Backend-only diagnostic field, never consumed by frontend — ✅ acceptable |

### C7-C12: WebSocket Derived Contracts

These are **frontend-only derived types** computed inside `useTradingCockpitStream.ts` from the normalized BotLog events. There is no corresponding backend contract — the backend emits dynamic `metadata` dicts.

## 3. Optional vs Required Fields

### Contracts with Optional Fields That Should Be Required

| Contract | Field | Current | Should Be | Reason |
|---|---|---|---|---|
| `AnalyticsPayload` | `winningTrades` | required `number` | optional 🟡 | Backend declares `Optional[int]` |
| `MarketStatusPayload` | `capital`, `dailyPnL`, `availableMargin` etc. | optional with `\| null` | nullable but required ✅ | Backend always emits these (may be null). Frontend pattern is correct. |
| `CurrentDecisionPayload` | `latencyMs`, `decisionAgeMs`, `lastUpdated`, `instrument` | optional | optional ✅ | These are bonus fields not guaranteed by all state machine transitions |

### Contracts with Fields That Should Be Optional

| Contract | Field | Current | Should Be | Reason |
|---|---|---|---|---|
| `AnalyticsPayload` | `sharpe` | `number` (required) | 🟡 optional | Sharpe may not be computable with few trades. Backend always returns `float` but may be 0. |
| `AnalyticsPayload` | `drawdown` | `number` (required) | 🟡 optional | Same reasoning |

## 4. Nullable Field Audit

| Contract | Nullable Fields | Why Nullable | Analysis |
|---|---|---|---|
| `CurrentDecisionPayload` | `probability`, `confidence`, `signalTimestamp`, `signalId`, `rejectedBy`, `rejectionReason`, `rejectionRule`, `traceId`, `latencyMs`, `decisionAgeMs`, `lastUpdated` | These are genuinely nullable — not available in all pipeline states | ✅ Correct — null means "not applicable in current state" |
| `MarketStatusPayload` | All numeric fields + `aiVersion`, `brokerStatus`, `latencyMs` | Optionally returned from different data sources | ✅ Correct — market may be closed, broker may be disconnected |
| `OptionChainResponse` | `expiry`, `pcr`, `pcr_sentiment`, `max_pain`, `flow_bias`, `strike_interval`, many chain row fields | Market may have no data yet | ✅ Correct |
| `AnalyticsPayload` | None declared | Backend returns `winningTrades` as Optional but frontend says required | 🟡 Minor — backend never returns null currently |
| `Instrument` (`currentDecision.ts`) | All fields optional (`id?`, `symbol?`, ...) | Instrument may be partially populated | 🟡 Consider if meaningful instrument should be fully populated or null |

## 5. Legacy / Deprecated Fields

### Fields That May Be Legacy

| Contract | Field | Why Might Be Legacy | Consumer Check |
|---|---|---|---|
| `CurrentDecisionPayload` | `executionBadge` | Duplicate of `executionStatus`. Backend sets `executionBadge: self._execution_status` (same value). | Check `CurrentDecisionCard.tsx` — it uses `execStatusText(decision?.state)` not `executionBadge` |
| `MarketStatusPayload` | `indiaVix` | Backend does NOT return this field. It was likely removed. | Zero consumers — frontend contract declares it but backend never provides it |
| `MarketStatusPayload` | `data_status` (partial) | Backend returns full `DataStatus` model with 13 fields, frontend only declares 4. | `Header.tsx` currently throws error — no actual consumer |

### 🟡 Finding: `executionBadge` is redundant

In the backend `current_decision_service.get_current()`:
```python
"executionBadge": self._execution_status,
```
The value is always identical to `executionStatus`. The frontend already uses `decision.state` in `execStatusText()` for badge display. This field could be removed once no consumers exist.

### 🔴 Finding: `indiaVix` has no backend producer

The `MarketStatusPayload` declares `indiaVix` but the backend `get_dashboard_header()` never emits it. The field was either:
- Removed from the backend during refactoring
- Never implemented in this version

**Impact:** Low — the frontend code accesses `data?.indiaVix ?? null` which safely evaluates to `null`. But it creates confusion.

## 6. Duplicate Fields

### Duplicate Concepts Across Contracts

| Concept | Field 1 | Field 2 | Location | Severity |
|---|---|---|---|---|
| **Signal source** | `event` (in BotLogEvent) | `stage` (in BotLogEvent) | `useTradingCockpitStream.ts` | 🟡 These serve different purposes — `event` is the event type, `stage` is the pipeline stage |
| **Status** | `status` (in `ExecutionLogItem.status`) | `level` (in `BotLogEvent.level`) | `useTradingCockpitStream.ts` | 🟡 Documented in Phase 13 — `status` is derived from `level` via string matching |
| **PnL** | `pnl` (string) in `TradeJourney` | `pnl` (number) in `PortfolioPosition` | Different types | 🟡 Different format — `TradeJourney.pnl` is a formatted string, `PortfolioPosition.pnl` is a number |
| **Place/Exit Price** | `entry` (string) in `TradeJourney` | `entryPrice` (number) in `PortfolioPosition` | Different types | 🟡 `TradeJourney` stores display strings, `PortfolioPosition` stores raw numbers |
| **Timestamp** | `time` (formatted string) in `TradeJourney` | `entryTime` (ISO string) in `PortfolioPosition` | Different types | 🟡 Different use cases |

### Duplicate Fields Within the Same Contract

| Contract | Field 1 | Field 2 | Analysis |
|---|---|---|---|
| `CurrentDecisionPayload` | `executionStatus: string` | `executionBadge: string` | 🟡 Always set to the same value by backend. Could be deduplicated. |
| `AnalyticsPayload` | `winRate: number` | `winningTrades: number` | ✅ Different concepts (rate vs count) |
| `MarketStatusPayload` | `marketStatus: string` | `data_status` dict | 🟡 `marketStatus` = "LIVE"/"CLOSED", `data_status` = per-field health. Different levels of detail. |

## 7. Naming Consistency

### camelCase vs snake_case

| Field | Convention | Where | Offending Contract(s) |
|---|---|---|---|
| `instrumentId` | camelCase | `ScannerCandidate`, `MarketTick`, `MarketAnalytics`, `OptionChainSnapshot` | ✅ Consistent in frontend contracts |
| `instrument_id` | snake_case | Metadata in BotLog events | ❌ Backend events use snake_case |
| `brainScore` | camelCase | `ScannerCandidate` | ✅ Frontend |
| `brain_score` | snake_case | BotLog metadata | ❌ Backend event |
| `riskScore` | camelCase | `ScannerCandidate` | ✅ Frontend |
| `risk_score` | snake_case | BotLog metadata | ❌ Backend event |
| `lastUpdated` | camelCase | `CurrentDecisionPayload` | ✅ |
| `last_updated` | snake_case | BotLog events | ❌ Backend event |
| `entryPrice` | camelCase | `PortfolioPosition` | ✅ |
| `entry_price` | snake_case | Broker status positions items | ❌ Backend broker API uses snake_case |

### Finding: Frontend REST contracts consistently use `camelCase` ✅

The frontend TypeScript contracts uniformly use `camelCase`. The backend Python REST endpoints also use `camelCase` (e.g., `marketStatus`, `bankNifty`, `availableMargin`). This is **consistent for REST APIs**.

The WebSocket event metadata is where `snake_case` leaks in because different backend producers use different conventions.

## 8. Type Safety

### `any` / `unknown` / `Record<string, any>` Usage

| Contract | Property | Type | Verdict |
|---|---|---|---|
| `OptionChainRow` | `ce_greeks` | `Record<string, unknown> \| null` | ✅ Acceptable — Greeks structure varies |
| `OptionChainRow` | `pe_greeks` | `Record<string, unknown> \| null` | ✅ Acceptable |
| `OptionChainResponse` | `gamma_zones` | `unknown[]` | ✅ Acceptable — structure varies |
| `OptionChainResponse` | `chain_quality` | `Record<string, unknown>` | ✅ Acceptable — quality metadata varies |
| `BotLogEvent` | `metadata` | `Record<string, unknown> \| undefined` | ✅ Acceptable — freeform metadata |
| `DashboardBrokerConnectionStatus` | None | All strongly typed | ✅ **Best in codebase** |
| `MarketStatusPayload` | `data_status` | Partially typed (only declares 4 of 13 fields) | 🟡 Could be more complete |
| `MarketTick` | `[key: string]: unknown` | Index signature | 🟡 May hide type errors |

### `as any` Casts

The `CurrentDecisionCard.tsx` uses `as any` in two places for `WidgetContainer` and `WidgetBody` props. These are V2 → shared-widget compatibility casts. Acceptable but worth tracking.

## 9. Shared Models

### Two Different `Instrument` Interfaces

| Property | Shared `types/instrument.ts` | Dashboard `Types/currentDecision.ts` |
|---|---|---|
| `id` | `string` (required) | `string` (optional) |
| `symbol` | `string` (required) | `string` (optional) |
| `tradingsymbol` | ❌ Missing | `string` (optional) |
| `exchange` | `string` (optional) | `string` (optional) |
| `segment` | ❌ Missing | `string` (optional) |
| `instrument_type` | ❌ Missing | `string` (optional) |
| `type` | `InstrumentType` (required) | ❌ Missing |
| `base` | `string` (optional) | ❌ Missing |
| `strike` | `number` (optional) | `number` (optional) |
| `option_type` | ❌ Missing | `string` (optional) |
| `optionType` | `"CE" \| "PE"` (optional) | ❌ Missing |
| `expiry` | `string` (optional) | `string` (optional) |
| `lotSize` | `number` (optional) | ❌ Missing |
| `tickSize` | `number` (optional) | ❌ Missing |
| `displayName` | `string` (required) | ❌ Missing |
| `isActive` | `boolean` (required) | ❌ Missing |
| `isTradable` | `boolean` (required) | ❌ Missing |

### 🟡 Finding: Two `Instrument` models exist for different purposes

The shared `Instrument` model in `shared/types/instrument.ts` is a **generic instrument registry** model with `isActive`, `isTradable`, `displayName`, etc. The dashboard's `Instrument` in `Types/currentDecision.ts` is a **transport model** representing what the backend emits for a single decision's instrument.

**These serve different purposes and should NOT be merged.** The shared model is for registry/config. The dashboard model is for transport.

### Potential Shared Model: `HealthStatus`

Both `dashboard_v2/Types/common.ts` and the `WidgetState` in `shared/types/widget-state.ts` define health/connection states:

- `dashboard_v2/Types/common.ts`: `HealthStatus = 'green' | 'yellow' | 'red' | 'neutral'`
- `shared/types/widget-state.ts`: `ConnectionState = 'connected' | 'disconnected' | 'reconnecting' | 'unavailable'`

These overlap but are not identical. Not worth consolidating unless the status visualization layer is unified.

## 10. Contract Size

### Contracts with Potentially Unrelated Fields

| Contract | Fields | Analysis |
|---|---|---|
| `MarketStatusPayload` | 13 fields | All relevant to market header display. `data_status` is borderline — it duplicates info available elsewhere. |
| `CurrentDecisionPayload` | 20 fields | All relevant to current decision display. Well-scoped. |
| `PortfolioResponse` | 3 top-level fields + nested objects | If this endpoint existed, the shape would be appropriate. |
| `OptionChainResponse` | 14 fields + chain array | All necessary for option chain table + footer summary. |

### UI-Only Fields

None found. All fields in the REST contracts correspond to backend responses.

### Backend-Only Fields

| Field | Contract | Notes |
|---|---|---|
| `_has_data` | Option chain response | Backend-only diagnostic — frontend never reads it |
| `protection.circuit_breaker` | Broker status | New field — frontend doesn't consume yet |
| `protection.rate_limiter` | Broker status | New field — frontend doesn't consume yet |

## 11. Derived Fields

### Frontend-Computed Fields

| Field | Contract | Computed From | Notes |
|---|---|---|---|
| `ScannerCandidate.instrumentId` | Derived by `candidateFromEvent()` | 16-level fallback chain | ✅ Transport model — the WS stream doesn't provide it directly |
| `ScannerCandidate.eligible` | Derived by `candidateFromEvent()` | `status !== "FAIL" && probability >= 60` | ✅ Pure computed field |
| `TradeJourney.pnlPositive` | Derived by `deriveTrades()` | Defaults to `true` always | 🟡 **Always true** — no real computation |
| `TradeJourney.pnl` | Derived as `"--"` | Always `"--"` | 🟡 **Always "--"** — never receives real PnL |
| `ExecutionLogItem.id` | Derived by `logItemFromEvent()` | `${timestamp}-${index}` | ✅ Synthetic ID |
| `ExecutionLogItem.reason` | Conditionally set by `logItemFromEvent()` | From `lifecycleMessage()` | ✅ |

### 🟡 Finding: `TradeJourney.pnlPositive` is always `true` and `pnl` is always `"--"`

The `deriveTrades()` function sets:
```typescript
pnl: "--",
pnlPositive: true,
```

These are **placeholder values that never get real data**. The backend BotLog events don't carry PnL data for the render trading journey. The `RecentTrades` component uses `mapPositionToTrade()` from `PortfolioPosition` to display real PnL, but the WS-derived trades show only placeholders.

**Impact:** The "Recent Trades" widget shows "--" for PnL on trades derived from the WebSocket stream. Only portfolio-mapped trades show real PnL.

## 12. API Evolution

### Future-Proofing Assessment

| Aspect | Current Status | Assessment |
|---|---|---|
| **New instruments** | `MarketStatusPayload` has fixed fields for 6 indices. Adding a 7th requires contract change. | 🟡 Acceptable for current scope. Consider `Record<string, number>` for dynamic indices. |
| **New scanners** | `ScannerCandidate` has fixed fields. New scanner metrics not in schema. | 🟡 Backend can add fields to metadata dict, but `ScannerCandidate` won't capture them. |
| **New analytics** | `AnalyticsPayload` has fixed fields. New metric requires contract update. | 🟡 Acceptable — analytics metrics are well-understood. |
| **New broker integrations** | `DashboardBrokerConnectionStatus` has generic fields (most are `string`/`number`). | ✅ Generic enough for new brokers. |
| **New execution engines** | `ExecutionLogItem` has generic `stage`/`metric`/`value` fields. | ✅ Generic by design. |
| **Scalability** | `OptionChainRow` uses fixed columns (CE/PE). Multi-leg strategies would need new fields. | 🟡 Acceptable for current index-options scope. |

## 13. Contract Usage

### Never-Referenced Properties

| Contract | Property | References | Verdict |
|---|---|---|---|
| `MarketStatusPayload` | `indiaVix` | Zero references in dashboard_v2 | 🟡 Remove from contract or add backend support |
| `MarketStatusPayload` | `data_status` | Zero direct references (Header.tsx throws) | 🟡 `data_status` is returned by backend but frontend never reads it |
| `CurrentDecisionPayload` | `executionBadge` | Zero references — frontend uses `execStatusText(state)` instead | 🟡 Consider deprecating if backend can stop emitting it |
| `AnalyticsPayload` | `equityCurve` | Zero references in dashboard_v2 | 🟡 `WinningEdgeCard` only shows top-level metrics, not the curve |
| `MarketTick` | `change`, `changePercent`, `high`, `low`, `open`, `prevClose`, `feedTimestamp`, `sequence` | These are defined but never consumed by dashboard_v2 widgets | 🟡 Defined for potential consumption by the shared market stream, not yet used |

### Rarely-Referenced Properties

| Contract | Property | Usage Count | Verdict |
|---|---|---|---|
| `CurrentDecisionPayload` | `latencyMs` | Only passed as `latency` to `WidgetContainer` | ✅ Light usage but justified |
| `CurrentDecisionPayload` | `instrument` | Not consumed by `CurrentDecisionCard.tsx` | 🟡 Contract has it, but UI doesn't render instrument info |

## 14. Serialization

### Date / Timestamp Handling

| Contract | Field(s) | Format | Analysis |
|---|---|---|---|
| `CurrentDecisionPayload` | `signalTimestamp`, `lastUpdated` | ISO-8601 string | ✅ Backend uses `isoformat()` |
| `MarketStatusPayload` | `currentTime` | Formatted clock string (`fmt_clock()`) | ✅ Display-oriented format |
| `DashboardBrokerConnectionStatus` | `timestamp` | ISO-8601 string | ✅ |
| `PortfolioResponse` | `timestamp`, `entryTime` | ISO-8601 string | ✅ |
| `OptionChainResponse` | `expiry` | Date string (e.g., "2024-07-25") | ✅ |
| `MarketTick` | `timestamp`, `feedTimestamp` | Unix epoch (number) | 🟡 WS stream uses epoch; REST uses ISO-8601 |

### Enum Handling

| Enum | Defined As | Used As | Analysis |
|---|---|---|---|
| `StageStatus` | `"PENDING" \| "RUNNING" \| "PASS" \| "FAIL"` | String matching in statusFromEvent | 🟡 String literals, not proper TypeScript enum |
| `TradeStatus` | `"Running" \| "Closed" \| "Rejected" \| "Cancelled"` | String literal | ✅ |
| `PositionStatus` | `"OPEN" \| "CLOSED" \| "PARTIAL"` | String literal | ✅ |
| `PositionSide` | `"LONG" \| "SHORT"` | String literal | ✅ |
| `ConnectionState` | `"connected" \| "disconnected" \| "reconnecting" \| "unavailable"` | String literal | ✅ |
| `LogLevel` | `"INFO" \| "SUCCESS" \| "WARNING" \| "ERROR"` | String literal | ✅ |

### Numeric Precision

| Contract | Field | Precision | Analysis |
|---|---|---|---|
| `MarketTick.ltp` | `number` | IEEE-754 double | ✅ Standard JS number |
| `CurrentDecisionPayload.probability` | `number \| null` | Backend rounds to 1 decimal (`round(float, 1)`) | ✅ |
| `CurrentDecisionPayload.confidence` | `number \| null` | Backend rounds to 1 decimal | ✅ |
| `OptionChainRow.*_ltp` | `number` | No precision guarantee | 🟡 Backend may return floats with varying precision |

### Optional Arrays / Empty Collections

| Contract | Array Field | Empty Behavior | Analysis |
|---|---|---|---|
| `PortfolioResponse.positions` | `PortfolioPosition[]` | Frontend defaults to `[]` if undefined | ✅ Safe |
| `OptionChainResponse.chain` | `OptionChainRow[]` | Can be `[]` when market closed | ✅ Frontend handles empty |
| `CurrentDecisionPayload.institutionalReasons` | `InstitutionalReason[]` | Can be `[]` | ✅ Always array |

## 15. Frontend Consumption

### Defensive Programming Patterns

| Pattern | Frequency | Example | Verdict |
|---|---|---|---|
| **Optional chaining** | High | `data?.summary?.equity`, `data?.broker?.connected` | ✅ Required — many fields are optional |
| **Nullish coalescing** | High | `??` throughout | ✅ Required |
| **Fallback strings** | High | `"--"` as default display value | ✅ Good UX |
| **Explicit null checks** | Medium | `if (netPnL === null) return "\u2014"` | ✅ Good practice |
| **Empty array defaults** | Medium | `positions ?? []` | ✅ Good practice |

### Contracts That Generate Excessive Defensive Code

| Contract | Why | Consumer Pain Level |
|---|---|---|
| `MarketStatusPayload` | 8 of 13 fields are `number \| null` optional | 🟡 Medium — every consumer must null-check |
| `OptionChainRow` | Many fields (`ce_iv`, `pe_iv`, etc.) are `number \| null` | 🟡 Low — market data naturally has gaps |
| `PortfolioPosition` | `stopLoss?`, `target?`, `confidence?`, `probability?` are optional | 🟡 Low — these are genuinely optional |

## Contract Matrix

| # | Contract | Backend Match | Legacy Fields | Nullable Fields | Optional Fields | Verdict |
|---|---|---|---|---|---|---|
| C1 | `MarketStatusPayload` | ❌ Mismatch | `indiaVix` (no backend source) | 8 numeric fields | 8 of 13 | ❌ Needs Cleanup |
| C2 | `CurrentDecisionPayload` | ✅ Aligned | `executionBadge` (redundant) | 9 fields | 4 fields | ✅ Already Correct |
| C3 | `AnalyticsPayload` | 🟡 Partial | None | None declared | None declared | 🟡 Optional Improvement |
| C4 | `DashboardBrokerConnectionStatus` | ✅ Aligned | None | Several | Several | ✅ Already Correct |
| C5 | `PortfolioResponse` | ❌ No matching endpoint | All fields (no backend source) | None declared | None declared | ❌ Needs Cleanup |
| C6 | `OptionChainResponse` | ✅ Aligned | None | Several | None | ✅ Already Correct |
| C7-C12 | WebSocket derived types | N/A (frontend-only) | `explicitBadge` etc. | Several | Several | 🟡 See Phase 13 |
| C13 | `MarketTick` | 🟡 Partial | None | Several | Several | 🟡 Optional Improvement |
| C14 | `MarketAnalytics` | 🟡 Partial | None | Several | None | 🟡 Optional Improvement |
| C15 | `OptionChainSnapshot` | 🟡 Partial | None | Several | None | 🟡 Optional Improvement |

## Property Cleanup Matrix

| Contract | Property | Keep | Remove | Rename | Required | Optional | Nullable | Reason |
|---|---|---|---|---|---|---|---|---|
| `MarketStatusPayload` | `finNifty` | ✅ | — | 🟡 Rename to `finnifty` | ✅ | — | — | Backend uses lowercase 'n' |
| `MarketStatusPayload` | `indiaVix` | — | ✅ Remove | — | — | — | — | No backend producer |
| `MarketStatusPayload` | `data_status` | ✅ | — | — | — | ✅ | — | Backend returns it; frontend doesn't consume it yet |
| `CurrentDecisionPayload` | `executionBadge` | — | 🟡 Deprecate | — | — | — | — | Identical to `executionStatus` |
| `CurrentDecisionPayload` | `latencyMs` | ✅ | — | — | — | ✅ | ✅ | Bonus field |
| `CurrentDecisionPayload` | `instrument` | ✅ | — | — | — | ✅ | — | Future-proof — not yet consumed |
| `AnalyticsPayload` | `winningTrades` | ✅ | — | — | 🟡 Make optional | — | — | Backend declares `Optional[int]` |
| `AnalyticsPayload` | `equityCurve` | ✅ | — | — | — | ✅ | — | Frontend doesn't consume but may in future |
| `TradeJourney` | `pnl` | ✅ | — | — | — | — | — | 🔴 Fix: should receive real PnL, not `"--"` |
| `TradeJourney` | `pnlPositive` | ✅ | — | — | — | — | — | 🔴 Fix: should be computed from real PnL |
| `DashboardBrokerConnectionStatus` | `protection` | ✅ | — | — | — | ✅ | — | New field from backend |

## Shared Contract Opportunities

| Candidate | Contracts | Merge? | Reason |
|---|---|---|---|
| **`Instrument`** | `shared/types/instrument.ts` vs `Types/currentDecision.ts` | ❌ Do not merge | Different purposes (registry vs transport) |
| **`MarketTick.ltp` + other index fields** | Repeated in `MarketStatusPayload`, `MarketTick`, `OptionChainResponse`, `Index Stream WS` | ❌ Do not merge | Different endpoints return different index subsets at different granularities |
| **`StageStatus`** | Used in 4 places (`ScannerCandidate`, `ExecutionLogItem`, `ScannerStage`, `TradingCockpitSnapshot`) | ✅ Could be shared | Already exported as `StageStatus` from `useTradingCockpitStream.ts` — consumers import it from there |
| **`ConnectionState`** | `shared/types/widget-state.ts` vs implicit usage in Dashboard V2 | ❌ Do not merge | Dashboard V2 uses its own connection detection based on `error`/`loading` |

## API Compatibility Risk

| # | Recommendation | Risk Level | Frontend Change | Backend Change | Breaking? |
|---|---|---|---|---|---|
| 1 | Remove `indiaVix` from `MarketStatusPayload` | 🟢 **Safe** | Remove property from contract | None needed | No |
| 2 | Rename `finNifty` → `finnifty` in `MarketStatusPayload` | 🟢 **Safe** | Rename property in contract + consumers | None needed — backend already produces `finnifty` | No |
| 3 | Deprecate `executionBadge` from `CurrentDecisionPayload` | 🟢 **Safe** | Remove usage from CurrentDecisionCard | Stop emitting field | 🟡 If removed from backend, old frontend breaks |
| 4 | Make `AnalyticsPayload.winningTrades` optional | 🟢 **Safe** | Change `number` → `number \| undefined` | None needed | No |
| 5 | Fix `PortfolioResponse` to match backend | 🔴 **Backend or Frontend** | Either align to backend's compound endpoints or create combined endpoint | Either create `GET /api/v2/portfolio` or frontend adapts | 🟡 Depends on approach |
| 6 | Add `finnifty`, `midcpnifty`, `bankex` to `useDashboard()` | 🟢 **Safe** | Add fields to MarketStatusPayload + pass to header | None needed — backend already returns them | No |
| 7 | Add `protection` to `DashboardBrokerConnectionStatus` (frontend) | 🟢 **Safe** | Add optional field to contract | None needed — backend already returns it | No |
| 8 | Replace `TradeJourney.pnl` placeholder with real data | 🔴 **Backend** | Update deriveTrades() to accept WS PnL | Ensure BotLog events carry PnL in metadata | 🟡 New WS field needed |

## Final Classification

| # | Checklist Item | Classification | Key Reason |
|---|---|---|---|
| 1 | **Contract Inventory** | ✅ Already Correct | All contracts documented, producers/consumers identified |
| 2 | **Backend ↔ Frontend Alignment** | ❌ Needs Cleanup | `PortfolioResponse` has no matching backend endpoint; `MarketStatusPayload` has `indiaVix` with no producer, and `finNifty` naming mismatch |
| 3 | **Optional vs Required Fields** | 🟡 Optional Improvement | `AnalyticsPayload.winningTrades` should be optional to match backend; otherwise well-typed |
| 4 | **Nullable Field Audit** | ✅ Already Correct | All nullable fields are genuinely nullable — pipeline states legitimately produce null |
| 5 | **Legacy / Deprecated Fields** | 🟡 Optional Improvement | `executionBadge` is redundant; `indiaVix` is orphaned |
| 6 | **Duplicate Fields** | 🟡 Optional Improvement | `executionBadge` duplicates `executionStatus`; otherwise well-structured |
| 7 | **Naming Consistency** | 🟡 Optional Improvement | Frontend REST contracts consistently use `camelCase`; WebSocket metadata is mixed camelCase/snake_case |
| 8 | **Type Safety** | ✅ Already Correct | Minimal `any`/`unknown` usage, all justified for freeform metadata. Broker status contract is exemplar. |
| 9 | **Shared Models** | ✅ Already Correct | Two `Instrument` models serve different purposes — correctly kept separate |
| 10 | **Contract Size** | ✅ Already Correct | No bloated contracts; each serves its widget scope |
| 11 | **Derived Fields** | ❌ Needs Cleanup | `TradeJourney.pnl` always `"--"` and `pnlPositive` always `true` — placeholder values never replaced |
| 12 | **API Evolution** | ✅ Already Correct | Contracts are sufficiently generic for new instruments/scanners/brokers |
| 13 | **Contract Usage** | 🟡 Optional Improvement | `indiaVix`, `executionBadge`, `equityCurve` have zero consumers; `data_status` not consumed |
| 14 | **Serialization** | ✅ Already Correct | ISO-8601 consistent for REST; epoch acceptable for WS; enums as string literals |
| 15 | **Frontend Consumption** | ✅ Already Correct | Defensive coding patterns appropriate for data quality; nullability is well-handled |

---

## Summary of Required Changes

### 🔴 P0 — Must Fix

| # | Contract | Issue | Fix | Risk |
|---|---|---|---|---|
| 1 | `PortfolioResponse` | No matching backend endpoint | Either create `GET /api/v2/portfolio` backend endpoint or refactor frontend to use separate `/portfolio/summary` + `/portfolio/open-positions` | Requires Backend or Frontend Change |
| 2 | `MarketStatusPayload` | `finNifty` vs `finnifty` naming mismatch | Rename frontend field to `finnifty` to match backend | Safe |
| 3 | `TradeJourney.pnl` / `pnlPositive` | Always placeholder values | Either (a) derive real PnL from WS events or (b) remove PnL display from WS-derived trades | Requires Backend Change (new WS field) |

### 🟡 P1 — Should Fix

| # | Contract | Issue | Fix | Risk |
|---|---|---|---|---|
| 4 | `MarketStatusPayload` | `indiaVix` has no backend producer | Remove property from contract | Safe |
| 5 | `CurrentDecisionPayload` | `executionBadge` duplicates `executionStatus` | Deprecate and remove | Safe if frontend no longer references it |
| 6 | `AnalyticsPayload` | `winningTrades` should be optional | Change to `winningTrades?: number` | Safe |
| 7 | `MarketStatusPayload` | Missing `finnifty`, `midcpnifty`, `bankex` fields | Add optional fields to contract | Safe |
| 8 | `DashboardBrokerConnectionStatus` | Missing `protection` field | Add optional `protection` to contract | Safe |

### 🟢 P2 — Optional

| # | Contract | Issue | Fix | Risk |
|---|---|---|---|---|
| 9 | `MarketStatusPayload` | `data_status` not consumed | Leave as-is or separate into structured health indicator | Safe |
| 10 | `AnalyticsPayload` | `equityCurve` not consumed | Keep for future use | Safe |

### ❌ Skip

| # | Recommendation | Reason |
|---|---|---|
| Merge shared `Instrument` models | Different purposes (registry vs transport) |
| Merge `ConnectionState` with `HealthStatus` | Overlap but not identical; different consumers |
| Add JSON Schema validation | Good practice but not blocking current operations |
| Convert all WS metadata to camelCase | Phase 13 already covers this — deprecate gradually |

---

*End of Phase 14 Report*

