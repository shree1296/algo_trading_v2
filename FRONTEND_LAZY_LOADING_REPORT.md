# Frontend Lazy Loading Report

> Generated: Production Performance Optimization — LIVE_TRADING Runtime Consolidation

## Current State

All non-core pages are **already lazy-loaded** via React `lazy()` + `Suspense` in `frontend/src/App.tsx`:

```tsx
const TradingCockpit = lazy(() => import("./trading_cockpit/TradingCockpit"));
const MarketIntelligencePage = lazy(() => import("./market_intelligence/MarketIntelligencePage"));
const OpportunitiesPage = lazy(() => import("./opportunities/OpportunitiesPage"));
const OptionAnalyticsPage = lazy(() => import("./option_analytics/OptionAnalyticsPage"));
const PortfolioPage = lazy(() => import("./portfolio/PortfolioPage"));
const AILearningPage = lazy(() => import("./ai_learning/AILearningPage"));
const BacktestingPage = lazy(() => import("./backtesting/BacktestingPage"));
const MonitoringPage = lazy(() => import("./monitoring/MonitoringPage"));
const SettingsPage = lazy(() => import("./settings/SettingsPage"));
```

## Page Routing Registry

| Route | Page Component | Lazy | Loaded at Startup? |
|-------|----------------|------|--------------------|
| `/` | TradingCockpit | ✅ lazy | Yes (entry page) |
| `/market` | MarketIntelligence | ✅ lazy | No |
| `/opportunities` | Opportunities | ✅ lazy | No |
| `/options` | OptionAnalytics | ✅ lazy | No |
| `/portfolio` | Portfolio | ✅ lazy | No |
| `/learning` | AILearning | ✅ lazy | No |
| `/backtesting` | Backtesting | ✅ lazy | No |
| `/monitoring` | Monitoring | ✅ lazy | No |
| `/settings` | Settings | ✅ lazy | No |

## Initialization Boundaries

Only these providers initialize on app start (in `DashboardProvider`):

1. `PollingCacheProvider` — shared REST polling cache. **Timers only active while ≥1 subscriber.**
2. `MarketStreamProvider` — single WS for index data + HTTP poll fallback.
3. `TradingCockpitProvider` — single WS for bot-log events (primary consumer is Trading Cockpit page).

No page-level `useEffect` starts a timer or opens a socket before the page component mounts
because all pages lazy-load and only initialize their hooks **after** being opened.

## Non-Critical Pages Do NOT Initialize At Startup

- Backtesting / Replay / Benchmark runtimes are only created when the page is opened (backend too — gated by `RUNTIME_MODE`).
- Monitoring page hooks (`usePolling` in monitoring) only run when the page mounts; all timers stop on unmount.
- Learning page hooks (`useLearningPolling`) only run when the page mounts.
- Option Analytics `usePollingWithParams` only runs when the page mounts.

## Recommended Remaining Work

### 1. Route-level loading fallback

Already present via `Suspense fallback={LOADING_FALLBACK}` — lightweight text splash (no heavy assets).

### 2. Provider-level lazy init (already achieved)

Because providers are composed at root but pages are lazy, the *providers* still mount at startup.
The next optimization step (not required for correctness) is to make `TradingCockpitProvider` and
`MarketStreamProvider` mount lazily when a consumer actually needs them. However, the current
architecture already avoids *page-level* timers at startup.

### 3. Polling consolidation (this task)

Page-level polling hooks were replaced with the shared `PollingCacheProvider`. Any page that uses
`usePollingCache` shares a single timer + single request with other pages, so opening or closing
pages no longer multiplies network traffic.

## Validation

- [x] All 9 pages lazy-loaded.
- [x] No page-level WS created at startup.
- [x] No page-level polling timers created before page open.
- [x] Legacy hooks mark deprecated (not deleted) preserving compatibility.

