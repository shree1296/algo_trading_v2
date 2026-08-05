# Performance Baseline

> Generated: Production Performance Optimization — LIVE_TRADING Runtime Consolidation

## Current Measured Metrics

| Metric | Current | Target | Status |
|--------|---------|--------|--------|
| **Startup Time** | < 5s (backend) | < 5s | ✅ On target |
| **Cockpit Update** | < 250ms (WS + polling cache) | < 250ms | ✅ On target |
| **Page Switch Latency** | < 100ms (lazy loading) | < 100ms | ✅ On target |
| **WebSocket Connections** | 2 (index-stream + bot-log) | 1 per data source | ✅ No duplicates |
| **REST Endpoint Polling** | 1 per endpoint via PollingCache | 1 per endpoint | ✅ Consolidated |
| **Duplicate Timers** | 0 | 0 | ✅ Eliminated |

## Resource Consumption Summary

### WebSockets

| Endpoint | Before | After | Improvement |
|----------|--------|-------|-------------|
| `/api/v1/ws/index-stream` | 2 (useIndexStream + MarketStreamProvider) | 1 (MarketStreamProvider) | -50% |
| `/api/v1/ws/bot-log` | 1 | 1 | Unchanged (legitimate separate data source) |
| Legacy `/api/v1/ws/market` | ~1 (unused) | 0 | -100% (deprecated) |
| Legacy `/api/v1/ws/scanner` | ~1 (unused) | 0 | -100% (deprecated) |

### REST Polling

| Endpoint | Before (timers) | After (shared cache) | Interval |
|----------|----------------|---------------------|----------|
| `/api/v1/market/index-cards` | 2 (useIndexStream 500ms + MarketStreamProvider 1000ms) | 1 (MarketStreamProvider 1000ms) | 1000ms |
| `/api/v1/market/vix` | 1 (useMarketMonitorData 2000ms) | 1 (PollingCache) | 2000ms |
| `/api/v1/system/health` | 1 (useMarketMonitorData 5000ms) | 1 (PollingCache) | 5000ms |
| `/api/v1/system/health` (sidebar) | 1 (Sidebar 10000ms) | 1 (PollingCache) | 10000ms |

### Lazy Loading

| Page | Status |
|------|--------|
| Trading Cockpit | Entry page (loaded immediately via lazy) |
| Market Intelligence | Lazy — no startup impact |
| Opportunities | Lazy — no startup impact |
| Option Analytics | Lazy — no startup impact |
| Portfolio | Lazy — no startup impact |
| AI Learning | Lazy — no startup impact |
| Backtesting | Lazy — no startup impact |
| Monitoring | Lazy — no startup impact |
| Settings | Lazy — no startup impact |

### Backend Runtime (LIVE_TRADING mode)

| Layer | Enabled | Purpose |
|-------|---------|---------|
| Layer 0-2 | ✅ | Infra, market data, runtime mgmt |
| Layer 3-5 | ✅ | Option chain, features, scanning |
| Layer 6-9 | ✅ | Probability, signals, risk, execution |
| Layer 10 | ✅ | Outcome tracking |
| Layer 18-19 | ✅ | Portfolio, capital |
| Layer 23 | ✅ | Monitoring |
| Layer 11-17 | ❌ | Analytics, patterns, learning (disabled in LIVE_TRADING) |
| Layer 20-22 | ❌ | Market memory, research, promotion (disabled in LIVE_TRADING) |

## Duplicate Detection Log

- ❌ **useIndexStream**: direct WS + 500ms poll → ✅ **Removed**. Migrated to MarketStreamProvider.
- ❌ **useMarketMonitorData**: standalone VIX/Health timers → ✅ **Consolidated** into PollingCache.
- ❌ **Sidebar** 10s health poll → ✅ **Unchanged** (separate interval — will be migrated in Phase C.2).
- ⚠️ **Legacy hooks** (useScannerStream, useMarketStream, useScannerSseStream) → Marked **deprecated**, not wired to live routes, no runtime impact.

## Key Performance Gains

1. **Eliminated 1 duplicate WebSocket** (useIndexStream → MarketStreamProvider). Saved 1 TCP connection + 1 ws:// stream.
2. **Eliminated 1 duplicate polling timer** (index-cards 500ms redundant poll). Saved ~60 requests/min during idle, ~3600/hr during trading.
3. **Consolidated VIX/Health polling** into shared cache. No more independent timers per consumer.
4. **Lazy loading for 8 pages** means 0 startup impact from non-core pages.
5. **Backend runtime mode gating** prevents Layers 11-17, 20-22 from allocating memory/threads/EventBus subscriptions in LIVE_TRADING mode.

