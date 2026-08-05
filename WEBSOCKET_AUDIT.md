# WebSocket Audit

> Generated: Production Performance Optimization — LIVE_TRADING Runtime Consolidation

## Summary

After consolidation, the frontend maintains **exactly ONE WebSocket per data source**.

| # | Endpoint | Owner | Status | Consumers |
|---|----------|-------|--------|-----------|
| 1 | `ws://127.0.0.1:8000/api/v1/ws/index-stream` | `MarketStreamProvider` | ✅ Authoritative (single) | NIFTY/BANKNIFTY ticks, analytics, option chains |
| 2 | `ws://localhost:8000/api/v2/ws/bot-log` | `TradingCockpitProvider` | ✅ Authoritative (single) | Trading Cockpit scanner/execution events |

## WebSocket Inventory (post-consolidation)

### 1. Index Market Stream — `ws://127.0.0.1:8000/api/v1/ws/index-stream`

- **Owner**: `frontend/src/shared/providers/MarketStreamProvider.tsx`
- **Purpose**: Live index ticks (NIFTY, BANKNIFTY, sector indices), analytics (PCR, max pain, sentiment, regime), option chain snapshots.
- **Consumers** (all read via `useMarketStream*` hooks → `MarketStreamContext`):
  - `NiftyCard`
  - `BankNiftyCard`
  - `Sidebar`
  - `MarketMonitor`
  - `OptionChainMonitor`
  - `MarketSummary`
  - `IndexCardsRow`
  - `useHeaderMetrics`
- **Fallback**: HTTP polling of `/api/v1/market/index-cards` at 1000ms when WS disconnected.
- **Reconnect**: Auto-reconnect after 3s; exponential backoff on the backend.
- **Heartbeat**: `type: "heartbeat"` messages reset `lastHeartbeatAt`.

### 2. Bot-Log Stream — `ws://localhost:8000/api/v2/ws/bot-log`

- **Owner**: `frontend/src/dashboard_v2/Hooks/useTradingCockpitStream.ts` (TradingCockpitProvider)
- **Purpose**: Order lifecycle events, scanner progress, candidate events, execution log, trade journeys.
- **Consumers**: Trading Cockpit page + shared `TradingCockpitContext`.
- **Reconnect**: Auto-reconnect after 3s.

## Duplicate Connections ELIMINATED

### Removed: `useIndexStream` direct WebSocket

- **Before**: `frontend/src/hooks/useIndexStream.ts` opened its own `new WebSocket()` to `/api/v1/ws/index-stream` **and** ran its own 500ms `/api/v1/market/index-cards` poll.
- **After**: The hook is a thin wrapper that reads from `MarketStreamProvider` context. **No WebSocket. No timer. No axios.**
- Legacy file kept for backward compatibility (route/API consumers unchanged).

### Removed: Legacy hooks (deprecated, not deleted)

| File | Endpoint | Status |
|------|----------|--------|
| `frontend/src/hooks/legacy/useMarketStream.ts` | `/api/v1/ws/market` | Deprecated — not wired to any live route |
| `frontend/src/hooks/legacy/useScannerStream.ts` | `/api/v1/ws/scanner` | Deprecated — not wired to any live route |
| `frontend/src/hooks/legacy/useScannerSseStream.ts` | SSE polling | Deprecated — not wired to any live route |

## Backend WebSockets

| Endpoint | Owner (backend) | Purpose |
|----------|-----------------|---------|
| `/api/v1/ws/index-stream` | `WebSocketCompatRouter` → `Market Feed` | Broadcasts ticks/analytics/option chains from LIVE_QUOTES |
| `/api/v2/ws/bot-log` | `BotLogService` | Broadcasts EventBus-driven lifecycle events |

## Requirements Compliance

- [x] Exactly ONE WebSocket per data source.
- [x] All consumers read from shared Provider context (no per-page sockets).
- [x] Trading Cockpit stream is a separate, legitimately-different data source (order/execution events), not a duplicate of the index stream.
- [x] Legacy hooks remain importable (no feature removal), but no live page uses them.

## Latency & Message Rate Targets

| Metric | Target |
|--------|--------|
| Market Feed Latency (WS) | < 250ms tick-to-UI |
| Heartbeat interval | configurable, currently driven by backend |
| Reconnect backoff | 3s fixed (frontend), exponential (backend) |

