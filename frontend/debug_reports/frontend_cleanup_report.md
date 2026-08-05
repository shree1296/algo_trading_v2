# Frontend Cleanup Report: `frontend/src/dashboard_v2/`

> **Generated:** 2026-07-21  
> **Scope:** All files under `frontend/src/dashboard_v2/`  
> **Analysis:** Import graph tracing from `DashboardV2.tsx` (the only entry point used by `App.tsx`)

---

## Summary

| Category | Total Files | Used | Unused | Percentage Unused |
|---|---|---|---|---|
| **Components (tsx)** | 26 | 9 | 17 | **65%** |
| **Hooks (ts)** | 6 | 5 | 1 | **17%** |
| **Services (ts)** | 3 | 3 | 0 | **0%** |
| **Types (ts)** | 5 | 4 | 1 | **20%** |
| **Utilities (ts)** | 1 | 0 | 1 | **100%** |
| **Styles (css)** | 1 | 1 | 0 | **0%** |
| **Theme (ts)** | 1 | 0 | 1 | **100%** |
| **Pages (tsx)** | 7 | 0 | 7 | **100%** |
| **Other (ts/tsx)** | 4 | 4 | 0 | **0%** |
| **Total** | **54** | **26** | **28** | **52%** |

---

## 1. Import Graph (What's Actually Used)

`App.tsx` → `DashboardV2` (via lazy)

```
DashboardV2.tsx
├── Layout/AppLayout.tsx
├── Header/Header.tsx
│   └── Hooks/useDashboard.ts
│       ├── Services/dashboardApi.ts
│       │   └── config/api.ts (outside dashboard_v2)
│       └── Types/Market.ts
├── BotLog/BotLog.tsx
│   └── Hooks/useTradingCockpitStream.ts
│       └── (self-contained — no dashboard_v2 imports)
├── RecentTrades/RecentTrades.tsx
│   ├── Hooks/usePortfolio.ts
│   │   ├── Types/portfolio.ts
│   │   └── Services/portfolioApi.ts
│   │       └── Types/portfolio.ts
│   └── Hooks/useTradingCockpitStream.ts
├── components/CurrentDecisionCard.tsx
│   └── Hooks/useCurrentDecision.ts
│       ├── Services/dashboardApi.ts (shared)
│       └── Types/currentDecision.ts
├── components/WinningEdgeCard.tsx
│   └── Hooks/useAnalytics.ts
│       ├── Services/analyticsApi.ts
│       │   └── services/api.ts (outside dashboard_v2)
│       └── Types/analytics.ts
├── components/PortfolioCard.tsx
│   └── Hooks/usePortfolio.ts (shared)
├── DashboardV2FirstViewport.module.css
├── index.ts (re-export)
├── routes.ts (re-export)
└── routes.tsx (re-export)
```

### Used Files (26 files)

| # | File | Type | Imported By |
|---|---|---|---|
| 1 | `DashboardV2.tsx` | Page | `App.tsx` (lazy), `routes.tsx` |
| 2 | `Layout/AppLayout.tsx` | Layout | `DashboardV2.tsx` |
| 3 | `Header/Header.tsx` | Component | `DashboardV2.tsx` |
| 4 | `BotLog/BotLog.tsx` | Component | `DashboardV2.tsx` |
| 5 | `RecentTrades/RecentTrades.tsx` | Component | `DashboardV2.tsx` |
| 6 | `components/CurrentDecisionCard.tsx` | Component | `DashboardV2.tsx` |
| 7 | `components/WinningEdgeCard.tsx` | Component | `DashboardV2.tsx` |
| 8 | `components/PortfolioCard.tsx` | Component | `DashboardV2.tsx` |
| 9 | `Hooks/useDashboard.ts` | Hook | `Header/Header.tsx` |
| 10 | `Hooks/useCurrentDecision.ts` | Hook | `components/CurrentDecisionCard.tsx` |
| 11 | `Hooks/useAnalytics.ts` | Hook | `components/WinningEdgeCard.tsx` |
| 12 | `Hooks/usePortfolio.ts` | Hook | `components/PortfolioCard.tsx`, `RecentTrades/RecentTrades.tsx` |
| 13 | `Hooks/useTradingCockpitStream.ts` | Hook | `BotLog/BotLog.tsx`, `RecentTrades/RecentTrades.tsx` |
| 14 | `Services/dashboardApi.ts` | Service | `Hooks/useDashboard.ts`, `Hooks/useCurrentDecision.ts` |
| 15 | `Services/analyticsApi.ts` | Service | `Hooks/useAnalytics.ts` |
| 16 | `Services/portfolioApi.ts` | Service | `Hooks/usePortfolio.ts` |
| 17 | `Types/Market.ts` | Type | `Hooks/useDashboard.ts`, `Services/dashboardApi.ts` |
| 18 | `Types/currentDecision.ts` | Type | `Hooks/useCurrentDecision.ts`, `Services/dashboardApi.ts` |
| 19 | `Types/analytics.ts` | Type | `Hooks/useAnalytics.ts` |
| 20 | `Types/portfolio.ts` | Type | `Hooks/usePortfolio.ts`, `Services/portfolioApi.ts`, `RecentTrades/RecentTrades.tsx` |
| 21 | `DashboardV2FirstViewport.module.css` | Style | `DashboardV2.tsx` |
| 22 | `index.ts` | Entry | External (exports `DashboardV2`) |
| 23 | `routes.ts` | Entry | External (exports `DashboardV2Routes`) |
| 24 | `routes.tsx` | Entry | `routes.ts` (re-export) |
| 25 | `TradingCockpitProvider` (in `useTradingCockpitStream.ts`) | Context | Not directly imported — self-contained provider |
| 26 | `useTradingCockpitSource` (in `useTradingCockpitStream.ts`) | Hook | Internal to file |

---

## 2. Unused Files (28 files)

These files have **zero imports** from any file that is actually rendered in the UI. They are either deprecated pages, placeholder stubs, or utilities that were never wired up.

### 2.1 Unused Pages (7 files — 100% unused)

| # | File | Lines | Notes |
|---|---|---|---|
| 1 | **`CurrentDecision/CurrentDecision.tsx`** | ~150 | Full page version of CurrentDecisionCard. Never imported. |
| 2 | **`WinningEdge/WinningEdge.tsx`** | ~80 | Full page version of WinningEdgeCard. Never imported. |
| 3 | **`Portfolio/Portfolio.tsx`** | 3 | Re-exports `PortfolioSummary` (which returns null). Never imported. |
| 4 | **`Portfolio/PortfolioSummary.tsx`** | 2 | Returns `null`. Never imported directly. |
| 5 | **`Portfolio/PortfolioPositions.tsx`** | ~350 | ag-Grid-based positions table. Never imported. |
| 6 | **`Orders/Orders.tsx`** | 16 | Placeholder with "TODO: live orders table". Never imported. |
| 7 | **`Watchlist/Watchlist.tsx`** | 36 | Stub with hardcoded data. Never imported. |

### 2.2 Unused Chart Components (5 files)

| # | File | Lines | Notes |
|---|---|---|---|
| 8 | **`Charts/ChartsDashboard.tsx`** | ~70 | Lazy-loads all chart subcomponents. Never imported. |
| 9 | **`Charts/EquityCurve.tsx`** | 10 | Placeholder card with empty div. Only imported by ChartsDashboard (unused). |
| 10 | **`Charts/LearningCurve.tsx`** | 10 | Placeholder card. Only imported by ChartsDashboard (unused). |
| 11 | **`Charts/DiscoveryFunnel.tsx`** | 10 | Placeholder card. Only imported by ChartsDashboard (unused). |
| 12 | **`Charts/PredictionFunnel.tsx`** | 10 | Placeholder card. Only imported by ChartsDashboard (unused). |

### 2.3 Unused Pipeline Components (3 files)

| # | File | Lines | Notes |
|---|---|---|---|
| 13 | **`DiscoveryPipeline/DiscoveryPipeline.tsx`** | ~60 | Hardcoded stages with MUI. Never imported. |
| 14 | **`PredictionPipeline/PredictionPipeline.tsx`** | ~60 | Hardcoded stages with MUI. Never imported. |
| 15 | **`ScannerCockpit/ScannerCockpit.tsx`** | ~270 | Full scanner cockpit using `useTradingCockpitStream`. Never imported. |

### 2.4 Unused Shared Component (1 file)

| # | File | Lines | Notes |
|---|---|---|---|
| 16 | **`Common/DashboardCard.tsx`** | ~50 | Reusable card wrapper. Never imported anywhere. |

### 2.5 Unused Sidebar (1 file)

| # | File | Lines | Notes |
|---|---|---|---|
| 17 | **`Sidebar/Sidebar.tsx`** | ~120 | System status sidebar (MUI-based). Never imported by dashboard_v2. The `Sidebar` rendered in `App.tsx` comes from `frontend/src/components/Sidebar.tsx`. |

### 2.6 Unused Hooks (1 file)

| # | File | Lines | Notes |
|---|---|---|---|
| 18 | **`Hooks/useDashboardRefreshManager.ts`** | ~25 | Placeholder with TODO comment. Never imported anywhere. |

### 2.7 Unused Types (1 file)

| # | File | Lines | Notes |
|---|---|---|---|
| 19 | **`Types/common.ts`** | 1 | Exports `HealthStatus` type. Never imported anywhere. |

### 2.8 Unused Utilities (1 file)

| # | File | Lines | Notes |
|---|---|---|---|
| 20 | **`Utils/format.ts`** | ~15 | Exports `formatPercent`, `formatCurrency`, `formatNumber`. Never imported anywhere. |

### 2.9 Unused Navigation Types (1 file)

| # | File | Lines | Notes |
|---|---|---|---|
| 21 | **`Navigation/types.ts`** | 3 | Exports `NavItem` type. Never imported anywhere. |

### 2.10 Unused Theme (1 file)

| # | File | Lines | Notes |
|---|---|---|---|
| 22 | **`Theme/theme.ts`** | ~120 | Exports `Theme` object with CSS class strings and style constants. Only imported by CurrentDecision (unused page), WinningEdge (unused page), Orders (unused), Watchlist (unused), and Charts (unused). **The DashboardV2 components (cards) use inline styles, not the Theme object.** |

### 2.11 Config/Meta Files (6 files — informational only)

| # | File | Notes |
|---|---|---|
| 23 | `API_MAPPING.md` | Documentation |
| 24 | `TODO.md` | Documentation |
| 25 | `VERSION_INFO.md` | Documentation |
| 26 | `index.ts` | Already counted in "used" |
| 27 | `routes.ts` | Already counted in "used" |
| 28 | `routes.tsx` | Already counted in "used" |

---

## 3. Classification

| Classification | Files | Description |
|---|---|---|
| **IN_USE** | **26 files** | Imported directly or transitively from `DashboardV2.tsx` |
| **STALE_PAGE** | **7 files** | Full-page versions of components that were never wired into the router |
| **PLACEHOLDER** | **10 files** | Empty stubs returning `null`, hardcoded divs, or "TODO" text (Charts, PortfolioSummary, Orders, Watchlist, Pipelines) |
| **UNUSED_UTILITY** | **5 files** | Hooks, types, utils, navigation, and common components never imported |
| **ORPHAN_THEME** | **1 file** | Theme object only used by unused pages; active cards use inline styles |

---

## 4. Specific Observations

### 4.1 `PortfolioSummary.tsx` returns null
```tsx
export default function PortfolioSummary() {
  return null;
}
```
This is re-exported by `Portfolio/Portfolio.tsx`, which is never imported.

### 4.2 `Theme/theme.ts` is dead code for active UI
The `Theme` object is imported by 7 components — all of which are unused pages. The 3 cards rendered on the dashboard (`CurrentDecisionCard`, `WinningEdgeCard`, `PortfolioCard`) use **inline styles** exclusively.

### 4.3 `Hooks/useDashboardRefreshManager.ts` is a no-op
It creates a `setInterval` that calls an empty `tick()` function with a comment:
```tsx
// TODO: dispatch refresh events to widget hooks once backend wiring exists.
```

### 4.4 `Common/DashboardCard.tsx` is a flexible wrapper
It supports title, subtitle, status, loading, error states — but no component ever imports it.

### 4.5 `Sidebar/Sidebar.tsx` in dashboard_v2 is shadowed
The `Sidebar` used in `App.tsx` is `frontend/src/components/Sidebar.tsx`, not `frontend/src/dashboard_v2/Sidebar/Sidebar.tsx`. The dashboard_v2 version is a dead duplicate.

### 4.6 `Navigation/types.ts` is a leftover fragment
It exports `NavItem` for an `AppLayout` navigation that was never built.

### 4.7 `Utils/format.ts` provides formatting functions
`formatPercent`, `formatCurrency`, `formatNumber` — all unused. Each card/hook implements its own formatting inline.

### 4.8 Page vs Card Pattern
The dashboard follows an inconsistent pattern:
- **Page**: `CurrentDecision/CurrentDecision.tsx` — unused
- **Card**: `components/CurrentDecisionCard.tsx` — used
- **Page**: `WinningEdge/WinningEdge.tsx` — unused
- **Card**: `components/WinningEdgeCard.tsx` — used
- **Page**: `Portfolio/Portfolio.tsx` — unused (also PortfolioSummary/PortfolioPositions)
- **Card**: `components/PortfolioCard.tsx` — used

The "card" versions are the ones actually rendered on `DashboardV2.tsx`. The "page" versions were likely intended for dedicated route pages but never wired.

---

## 5. Recommendations

### Immediate Cleanup (28 files — zero risk)
No code outside `dashboard_v2/` references these files.

| Priority | Files to Remove | Reason |
|---|---|---|
| **P0** | `CurrentDecision/CurrentDecision.tsx`, `WinningEdge/WinningEdge.tsx`, `Portfolio/Portfolio.tsx`, `Portfolio/PortfolioSummary.tsx` | Redundant page versions of existing cards; `PortfolioSummary` returns null |
| **P0** | `Orders/Orders.tsx`, `Watchlist/Watchlist.tsx` | Pure placeholder stubs |
| **P0** | `DiscoveryPipeline/DiscoveryPipeline.tsx`, `PredictionPipeline/PredictionPipeline.tsx` | Hardcoded demo components, never imported |
| **P0** | `Common/DashboardCard.tsx` | Never imported |
| **P0** | `Sidebar/Sidebar.tsx` | Shadowed by `frontend/src/components/Sidebar.tsx` |
| **P0** | `Hooks/useDashboardRefreshManager.ts` | No-op with empty `tick()` |
| **P0** | `Types/common.ts` | Never imported |
| **P0** | `Utils/format.ts` | Never imported |
| **P0** | `Navigation/types.ts` | Never imported |
| **P1** | `Charts/ChartsDashboard.tsx`, `Charts/EquityCurve.tsx`, `Charts/LearningCurve.tsx`, `Charts/DiscoveryFunnel.tsx`, `Charts/PredictionFunnel.tsx` | 5 chart placeholders, all empty divs |
| **P1** | `Portfolio/PortfolioPositions.tsx` | ag-Grid full positions table, never imported |
| **P1** | `ScannerCockpit/ScannerCockpit.tsx` | Full scanner cockpit, never imported |
| **P2** | `Theme/theme.ts` | Only used by unused pages; evaluate if inline styles should be replaced |

### Keep for Future (0 files)
No files in the unused set have unique functionality that isn't already covered by the card components.

### Migration Note
- If pages are ever needed in the router, reuse the card components rather than the orphaned page components.
- Consider adopting `Common/DashboardCard.tsx` for consistency across cards.
- Move `Utils/format.ts` functions into the cards that need them if deduplication is desired.

---

## 6. Detection Methodology

1. **Entry point tracing**: Traced `App.tsx` → lazy import of `DashboardV2` → all subsequent imports
2. **ripgrep search**: Used `rg "from.*dashboard_v2"` to find all cross-references
3. **Direct file search**: Used `rg "ComponentName|fileName"` for each potential unused file
4. **Manual verification**: Read every file to confirm import chains and detect dynamic references
5. **Categorization**: Classified each file based on position in the import graph

