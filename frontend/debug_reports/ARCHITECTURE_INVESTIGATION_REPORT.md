# Architecture Investigation Report — Trading Platform UI Not Reflecting New Architecture

**Date:** 2026-04-10  
**Investigator:** Automated Code Audit  
**Scope:** Full frontend architecture analysis across 15 investigation phases  
**Screenshot Evidence:** UI shows legacy "Trading Cockpit / Home" page instead of new architecture  
**Rule:** No code was modified — all findings are based on code inspection

---

## Executive Summary

The application is rendering the **legacy home page** instead of the **new architecture** due to a combination of issues:

1. **Two completely separate routing architectures exist in the codebase** — the new `App.tsx` (with `AppShell` + `NAVIGATION_MODULES`) and the legacy `components/Sidebar.tsx` + `components/Dashboard.tsx` (`Route path="/"`) simultaneously. The documentation (`docs/legacy_dashboard_ui.md`) confirms a previous App.tsx version that explicitly rendered legacy code at root `/`.

2. **Three sidebars exist** — `components/Sidebar.tsx` (legacy, points to stale routes like `/option-analytics`, `/ai-learning`), `dashboard_v2/Sidebar/Sidebar.tsx` (status panel-only, no navigation), and `layouts/AppShell/Navigation/NavigationSidebar.tsx` (new architecture with correct routes `/market`, `/options`, `/learning`).

3. **Only one page is reachable from the legacy sidebar** — `Trading Cockpit` at `/`. All other legacy sidebar links (`Option Analytics` → `/option-analytics`, `AI Learning` → `/ai-learning`, `Portfolio` → `/portfolio`) navigate to routes that don't render the new architecture page components. The new architecture routes (`/market`, `/options`, `/learning`) are completely unreachable from the legacy sidebar.

4. **DashboardV2 is orphaned** — it has its own independent router at `/dashboard-v2/*` inside `dashboard_v2/routes.tsx`, but it is **never mounted by App.tsx**. The current App.tsx has no reference to `DashboardV2` or `dashboard_v2`. It only exists as a standalone island.

5. **The `moduleRegistry.tsx` in `config/` is a stale duplicate** of the routing logic already in `App.tsx`, creating confusion about which is the source of truth.

---

## Phase 1 — Routing Investigation

### Current Routing Tree (from current `App.tsx`)

```
App.tsx (BrowserRouter)
  └── <Routes>
        └── <Route element={<AppShell />}>   ← Layout with NavigationSidebar + Outlet
              ├── / .............. TradingCockpit (lazy, Module: cockpit)
              ├── /market ........ MarketIntelligencePage (lazy, Module: market)
              ├── /opportunities . OpportunitiesPage (lazy, Module: opportunities)
              ├── /options ....... OptionAnalyticsPage (lazy, Module: options)
              ├── /portfolio ..... PortfolioPage (lazy, Module: portfolio)
              ├── /learning ...... AILearningPage (lazy, Module: learning)
              ├── /backtesting ... BacktestingPage (lazy, Module: backtesting)
              ├── /monitoring .... MonitoringPage (lazy, Module: monitoring)
              └── /settings ...... SettingsPage (lazy, Module: settings)
        └── Legacy Redirects (old → new)
        └── Fallback: * → /
```

### Expected Routing Tree (Target Architecture)

```
App.tsx (BrowserRouter)
  └── <Routes>
        └── <Route element={<AppShell />}>
              ├── / .............. TradingCockpit
              ├── /market ........ MarketIntelligencePage
              ├── /opportunities . OpportunitiesPage
              ├── /options ....... OptionAnalyticsPage
              ├── /portfolio ..... PortfolioPage
              ├── /learning ...... AILearningPage
              ├── /backtesting ... BacktestingPage
              ├── /monitoring .... MonitoringPage
              └── /settings ...... SettingsPage
        └── * → /
```

### Differences

| Aspect | Current App.tsx (NEW) | Expected | Legacy Doc (`docs/legacy_dashboard_ui.md`) |
|--------|----------------------|----------|-------------------------------------------|
| Root `/` | Renders via `<AppShell>` → `<NavigationSidebar>` + `<Outlet>` → `<TradingCockpit>` | Same | Rendered `Sidebar` + `Dashboard` directly inline |
| `/option-analytics` | Renders `<OptionAnalyticsPage>` via AppShell | Same | Legacy sidebar pointed to this route but rendered nothing (no route registered) |
| `/ai-learning` | Redirects to `/learning` via `LEGACY_REDIRECTS` | Same | Legacy sidebar pointed to this route |
| `/dashboard-v2/*` | **Not present** — No route for this | Not in App.tsx | Legacy App had `Route path="/dashboard-v2/*"` rendering `DashboardV2` |
| AppShell Layout | Uses `NavigationSidebar` from `AppShell/Navigation/` | Same | No AppShell — inline layout per route |

### Key Finding: The CURRENT `App.tsx` is actually CORRECT for the new architecture. If it's running as written, the new architecture should render. The problem is likely **stale build cache** or the **dev server not reloading the updated App.tsx**.

---

## Phase 2 — Sidebar Investigation

### THREE Sidebars Exist

| Sidebar | Location | Type | Used Where? |
|---------|----------|------|-------------|
| **Legacy Sidebar** | `frontend/src/components/Sidebar.tsx` | Navigation + Health | Documented in `docs/legacy_dashboard_ui.md` as rendered at root `/`. **NOT currently imported by App.tsx** |
| **DashboardV2 Sidebar** | `frontend/src/dashboard_v2/Sidebar/Sidebar.tsx` | Status Panel Only (no navigation) | Used by DashboardV2 (orphaned) |
| **AppShell NavigationSidebar** | `frontend/src/layouts/AppShell/Navigation/NavigationSidebar.tsx` | Navigation + Groups | **Used by current App.tsx** |

### Legacy Sidebar Navigation Items vs New Architecture Routes

| Menu Item | Legacy Sidebar Path | Legacy Renders | New Sidebar Path | New Renders | Status |
|-----------|--------------------|-----------------|-------------------|-------------|--------|
| Trading Cockpit | `/` | Legacy Dashboard (`components/Dashboard.tsx`) | `/` | `TradingCockpit` (new) | ✅ Implemented |
| Option Analytics | `/option-analytics` | Nothing (no route in legacy) | `/options` | `OptionAnalyticsPage` | ⚠️ Legacy path stale |
| Portfolio | `/portfolio` | Nothing (no route in legacy) | `/portfolio` | `PortfolioPage` | ✅ Same path |
| AI Learning | `/ai-learning` | Legacy AILearning (`components/AILearning.tsx`) | `/learning` | `AILearningPage` (new) | ⚠️ Legacy path stale |
| Backtesting | `/backtesting` | Nothing (no route in legacy) | `/backtesting` | `BacktestingPage` | ✅ Same path |
| System Monitor | `/monitoring` | Nothing (no route in legacy) | `/monitoring` | `MonitoringPage` | ✅ Same path |

### Finding: If the LEGACY sidebar is being rendered (instead of NavigationSidebar from AppShell), then:
- **Only "Trading Cockpit" (root `/`) is functional**
- All other legacy nav items navigate to paths that either redirect (via `LEGACY_REDIRECTS`) or go to pages not registered in the legacy routing
- The NEW navigation items (`Market Intelligence → /market`, `Opportunities → /opportunities`) are completely unreachable from the legacy sidebar

---

## Phase 3 — Page Investigation

| Page | File | Exists? | Used? | Imported? | Reachable? | Status |
|------|------|---------|-------|-----------|------------|--------|
| **TradingCockpit** | `frontend/src/trading_cockpit/TradingCockpit.tsx` | ✅ Yes | ✅ Yes (lazy in App.tsx) | ✅ `App.tsx` | ✅ Via `/` | ✅ ACTIVE |
| **MarketIntelligencePage** | `frontend/src/market_intelligence/MarketIntelligencePage.tsx` | ✅ Yes | ✅ Yes (lazy in App.tsx) | ✅ `App.tsx` | ✅ Via `/market` | ✅ ACTIVE |
| **OpportunitiesPage** | `frontend/src/opportunities/OpportunitiesPage.tsx` | ✅ Yes | ✅ Yes (lazy in App.tsx) | ✅ `App.tsx` | ✅ Via `/opportunities` | ✅ ACTIVE |
| **OptionAnalyticsPage** | `frontend/src/option_analytics/OptionAnalyticsPage.tsx` | ✅ Yes | ✅ Yes (lazy in App.tsx) | ✅ `App.tsx` | ✅ Via `/options` | ✅ ACTIVE |
| **PortfolioPage** | `frontend/src/portfolio/PortfolioPage.tsx` | ✅ Yes | ✅ Yes (lazy in App.tsx) | ✅ `App.tsx` | ✅ Via `/portfolio` | ✅ ACTIVE |
| **AILearningPage** | `frontend/src/ai_learning/AILearningPage.tsx` | ✅ Yes | ✅ Yes (lazy in App.tsx) | ✅ `App.tsx` | ✅ Via `/learning` | ✅ ACTIVE |
| **BacktestingPage** | `frontend/src/backtesting/BacktestingPage.tsx` | ✅ Yes | ✅ Yes (lazy in App.tsx) | ✅ `App.tsx` | ✅ Via `/backtesting` | ✅ ACTIVE |
| **MonitoringPage** | `frontend/src/monitoring/MonitoringPage.tsx` | ✅ Yes | ✅ Yes (lazy in App.tsx) | ✅ `App.tsx` | ✅ Via `/monitoring` | ✅ ACTIVE |
| **SettingsPage** | `frontend/src/settings/SettingsPage.tsx` | ✅ Yes | ✅ Yes (lazy in App.tsx) | ✅ `App.tsx` | ✅ Via `/settings` | ✅ ACTIVE |
| **DashboardV2** | `frontend/src/dashboard_v2/DashboardV2.tsx` | ✅ Yes | **NO** — Not imported by App.tsx | ❌ Not in App.tsx | ❌ `/dashboard-v2/*` not registered | 💀 ORPHANED |

### Finding: All NEW pages exist, are properly implemented, and are registered in the new App.tsx routing. The problem is that DashboardV2 is completely orphaned — it's an island with its own routes that are never mounted.

---

## Phase 4 — Component Investigation (Rendering Chain)

### What SHOULD render (Current App.tsx):

```
App.tsx
  └── DashboardProvider
        └── BrowserRouter
              └── Suspense (fallback: "Starting terminal services...")
                    └── Routes
                          └── Route element={<AppShell />}
                                ├── NavigationSidebar  ← NEW sidebar
                                ├── GlobalHeader
                                ├── <Outlet />         ← Page content
                                │     └── TradingCockpit  ← At "/"
                                ├── StatusBar
                                ├── DeveloperConsole
                                └── CommandPalette
```

### What the LEGACY doc says should render:

```
App.tsx (legacy version per docs/legacy_dashboard_ui.md)
  └── Router
        └── Suspense
              └── Routes
                    ├── Route "/" → <div><Sidebar /><main><Dashboard /></main></div>
                    │                 ├── Sidebar (components/Sidebar.tsx) ← LEGACY
                    │                 └── Dashboard (components/Dashboard.tsx) ← LEGACY
                    │                       ├── KPICards
                    │                       ├── OrdersTable
                    │                       ├── LiveScanner
                    │                       └── NiftyCard + BankNiftyCard
                    ├── Route "/dashboard-v2/*" → DashboardV2
                    ├── Route "/ai-learning" → <div><Sidebar /><main><AILearning /></main></div>
                    ├── Route "/history" → <div>Trade History Archive Locked</div>
                    └── Route "*" → Navigate to /dashboard-v2
```

### Finding: 
The **current** `App.tsx` source code correctly implements the new architecture. The **documented** legacy version (`docs/legacy_dashboard_ui.md`) describes an older App.tsx that rendered legacy components. The `legacy_dashboard_ui.md` file itself is a **historical reference of the OLD routing**, not the current code.

If the UI shows the legacy page, **the running application is either:**
1. **Loading a stale/cached build** from before App.tsx was updated
2. **The dev server (Vite) never hot-reloaded** the App.tsx changes
3. **A build artifact from the legacy code** is being served instead

---

## Phase 5 — Implementation Audit

| Feature | Expected Location | Implemented | Integrated | Status |
|---------|------------------|-------------|------------|--------|
| Trading Cockpit | `trading_cockpit/TradingCockpit.tsx` | ✅ Fully built | ✅ In App.tsx | ✅ Complete |
| Market Intelligence | `market_intelligence/MarketIntelligencePage.tsx` | ✅ Fully built | ✅ In App.tsx | ✅ Complete |
| Opportunities | `opportunities/OpportunitiesPage.tsx` | ✅ Fully built | ✅ In App.tsx | ✅ Complete |
| Option Analytics | `option_analytics/OptionAnalyticsPage.tsx` | ✅ Fully built | ✅ In App.tsx | ✅ Complete |
| Portfolio | `portfolio/PortfolioPage.tsx` | ✅ Fully built | ✅ In App.tsx | ✅ Complete |
| AI Learning | `ai_learning/AILearningPage.tsx` | ✅ Fully built | ✅ In App.tsx | ✅ Complete |
| Backtesting | `backtesting/BacktestingPage.tsx` | ✅ Fully built | ✅ In App.tsx | ✅ Complete |
| Monitoring | `monitoring/MonitoringPage.tsx` | ✅ Fully built | ✅ In App.tsx | ✅ Complete |
| Settings | `settings/SettingsPage.tsx` | ✅ Fully built | ✅ In App.tsx | ✅ Complete |
| Dashboard V2 | `dashboard_v2/DashboardV2.tsx` | ✅ Fully built | ❌ **NOT integrated** | 💀 Orphaned |

### Finding: All 9 new pages are implemented and integrated into App.tsx. DashboardV2 is the only orphan. If the new architecture is not rendering, it's NOT because pages aren't implemented — they all are.

---

## Phase 6 — Dead Code Investigation

| Component | File | Referenced | Used | Status |
|-----------|------|------------|------|--------|
| **DashboardV2** | `dashboard_v2/DashboardV2.tsx` | ✅ Exists | ❌ Not imported in App.tsx | 💀 Orphaned — no route mounts it |
| **Dashboard (legacy)** | `components/Dashboard.tsx` | ✅ Exists | ❌ Not imported in current App.tsx | 📄 Dead code (historical) |
| **Sidebar (legacy)** | `components/Sidebar.tsx` | ✅ Exists | ❌ Not imported in current App.tsx | 📄 Dead code (historical) |
| **AILearning (legacy)** | `components/AILearning.tsx` | ✅ Exists | ❌ Not imported in current App.tsx | 📄 Dead code (historical) |
| **MarketMonitor (legacy)** | `components/MarketMonitor.tsx` | ✅ Exists | ❌ Not imported anywhere | 📄 Dead code |
| **MarketMonitorHeader (legacy)** | `components/MarketMonitorHeader.tsx` | ✅ Exists | ❌ Not imported anywhere | 📄 Dead code |
| **OptionChainMonitor (legacy)** | `components/OptionChainMonitor.tsx` | ✅ Exists | ❌ Not imported anywhere | 📄 Dead code |
| **DiagnosticsPanel (legacy)** | `components/DiagnosticsPanel.tsx` | ✅ Exists | ❌ Not imported anywhere | 📄 Dead code |
| **DashboardV2Routes** | `dashboard_v2/routes.tsx` | ✅ Exists | ❌ Not imported in App.tsx | 💀 Orphaned |
| **moduleRegistry** | `config/moduleRegistry.tsx` | ✅ Exists | ❌ Not imported in App.tsx | 📄 Stale duplicate of App.tsx logic |

---

## Phase 7 — Import Chain Investigation

### CURRENT App.tsx Import Chain (New Architecture):

```
App.tsx
  ├── import TradingCockpit from "trading_cockpit/TradingCockpit"           ✅
  ├── import MarketIntelligencePage from "market_intelligence/MarketIntelligencePage" ✅
  ├── import OpportunitiesPage from "opportunities/OpportunitiesPage"       ✅
  ├── import OptionAnalyticsPage from "option_analytics/OptionAnalyticsPage" ✅
  ├── import PortfolioPage from "portfolio/PortfolioPage"                   ✅
  ├── import AILearningPage from "ai_learning/AILearningPage"               ✅
  ├── import BacktestingPage from "backtesting/BacktestingPage"             ✅
  ├── import MonitoringPage from "monitoring/MonitoringPage"               ✅
  ├── import SettingsPage from "settings/SettingsPage"                     ✅
  ├── import AppShell from "layouts/AppShell/AppShell"                     ✅
  └── import NAVIGATION_MODULES from "layouts/AppShell/Navigation/modules" ✅
```

### LEGACY App.tsx Import Chain (per docs/legacy_dashboard_ui.md):

```
App.tsx (legacy)
  ├── import Dashboard from "components/Dashboard"                          ✅ (legacy)
  ├── import DashboardV2 from "dashboard_v2/DashboardV2"                    ✅ (legacy)
  ├── import Sidebar from "components/Sidebar"                              ✅ (legacy)
  ├── import AILearning from "components/AILearning"                       ✅ (legacy)
  └── import { Switch, Route } from "react-router-dom"                     ✅ (older react-router)
```

### No stale/wrong/duplicate/legacy imports in CURRENT App.tsx
All imports in the current App.tsx point to the new architecture components. **The import chain is correct.**

---

## Phase 8 — Build Investigation

### Vite Configuration (`vite.config.ts`)

```ts
export default defineConfig({
  plugins: [react()],
  server: {
    host: '0.0.0.0',
    port: 5173,
  },
})
```

### Build Scripts (`package.json`)

```json
{
  "dev": "vite",
  "build": "tsc -b && vite build",
  "preview": "vite preview"
}
```

### Key Findings:

1. **No cache-clearing mechanisms** — The standard `vite` dev command (`npm run dev`) does NOT clear the Vite cache. Vite uses file-watching and hot module replacement (HMR), but if changes to `App.tsx` were made while the dev server was already running, HMR should pick them up.

2. **No `--force` flag used** — Vite caches pre-bundled dependencies in `node_modules/.vite/`. Running `vite --force` clears this cache. The dev script is just `vite`.

3. **If the dev server was started before App.tsx was updated**, it might still serve the old version if HMR failed. A full restart of the dev server (`Ctrl+C` then `npm run dev`) is needed.

4. **Potential browser cache** — The browser may cache `index.html` and compiled JS bundles. Hard refresh (`Ctrl+F5` / `Cmd+Shift+R`) would bypass this.

5. **TypeScript build step (`tsc -b`)** — The build script runs `tsc -b` before `vite build`. If TypeScript compilation errors exist, the build fails silently and the old bundle persists.

---

## Phase 9 — API Investigation

Every new page has its own hooks and services:

| Page | Hooks | Services/API | Connected? |
|------|-------|-------------|------------|
| TradingCockpit | `useDashboardRefreshManager` (from dashboard_v2) | Uses dashboard_v2 hooks | ✅ Connected |
| MarketIntelligence | Uses internal hooks under `market_intelligence/hooks/` | Has services under `market_intelligence/services/` | ✅ Connected |
| Opportunities | `useOpportunityFilters` (internal) | Has services under `opportunities/services/` | ✅ Connected |
| OptionAnalytics | Uses `OptionAnalyticsProvider` | Has services under `option_analytics/services/` | ✅ Connected |
| Portfolio | Internal hooks | Has services under `portfolio/services/` | ✅ Connected |
| AILearning | 9 hooks + services | Has services under `ai_learning/services/` | ✅ Connected |
| Backtesting | 10 hooks + BacktestProvider | Has services under `backtesting/services/` | ✅ Connected |
| Monitoring | Has hooks + providers | Has services under `monitoring/services/` | ✅ Connected |

### Finding: All new pages have their own hooks and API services. However, `API_MAPPING.md` in `dashboard_v2/` is largely TODO — it says most widget-to-endpoint mappings are not yet determined. This means even if pages render, the data they display may be incomplete.

---

## Phase 10 — Component Mapping

| Visible Widget | Source Component | File | Legacy/New |
|---------------|-----------------|------|------------|
| NIFTY Card | `KPIBar` (new) / `NiftyCard` (legacy) | `trading_cockpit/components/KPIBar/` / `components/NiftyCard.tsx` | ✅ New KPIBar at `/` / 📄 Legacy in `components/` |
| BANKNIFTY Card | `KPIBar` (new) / `BankNiftyCard` (legacy) | Same as above / `components/BankNiftyCard.tsx` | ✅ New / 📄 Legacy |
| VIX Card | `KPIBar` (new) | `trading_cockpit/components/KPIBar/KPIBar.tsx` | ✅ New |
| Current Decision | `CurrentDecisionCard` (new) | `trading_cockpit/components/CurrentDecision/CurrentDecisionCard.tsx` | ✅ New |
| Scanner | `LiveScannerLeaderboard` (new) / `LiveScanner` (legacy) | `trading_cockpit/components/Scanner/` / `components/LiveScanner.tsx` | ✅ New / 📄 Legacy |
| Winning Edge | `WinningEdgePanel` (new) | `trading_cockpit/components/WinningEdge/WinningEdgePanel.tsx` | ✅ New |
| Sidebar | `NavigationSidebar` (new) / `Sidebar` (legacy) / `dashboard_v2/Sidebar` (v2) | Three different files | ⚠️ THREE exist |
| Bot Log | `BotRunLog` (new) | `trading_cockpit/components/Logs/BotRunLog.tsx` | ✅ New |
| AI Reasoning | `AIReasoning` (new) | `trading_cockpit/components/AI/AIReasoning.tsx` | ✅ New |
| System Health | `SystemHealthRibbon` (new) | `trading_cockpit/components/Health/SystemHealthRibbon.tsx` | ✅ New |

---

## Phase 11 — Architecture Drift

### EXPECTED Architecture (Target):

```
Trading Cockpit (/)
  └── KPIBar, CurrentDecisionCard, WinningEdgePanel, LiveScannerLeaderboard
       OpportunityQueue, PortfolioSummary, RecentExecutions, BotRunLog
       AIReasoning, SystemHealthRibbon

Market Intelligence (/market)
  └── MarketKPIBar, MarketBreadth, RegimeSummary, SectorRotation
       MoneyFlow, RelativeStrength, IndustryRanking, MarketHeatmap
       MarketLeaders, MarketCommentary

Opportunities (/opportunities)
  └── OpportunityKPIBar, OpportunityFiltersBar, OpportunityTable
       OpportunityDrawer

Option Analytics (/options)
  └── InstrumentSelector, ExpirySelector, ChainKPIBar, OptionChainPanel
       GreeksPanel, IVSmilePanel, PCRMaxPainPanel, OIAnalyticsPanel
       IntradayAnalyticsPanel, AIInsightsPanel

Portfolio (/portfolio)
  └── PortfolioKPIBar, OpenPositionsPanel, PortfolioSummaryPanel
       ClosedTradesPanel, PnLAnalyticsPanel, CapitalAllocationPanel
       DrawdownPanel, PerformanceMetricsPanel, EquityCurvePanel
       RiskSummaryPanel, PortfolioAIInsightsPanel

AI Learning (/learning)
  └── LearningKPIBar, PatternDiscoveryPanel, LearningQueuePanel
       PromotionQueuePanel, ModelAccuracyPanel, ConfidenceCalibrationPanel
       FeatureImportancePanel, PatternLibraryPanel, LearningInsightsPanel

Backtesting (/backtesting)
  └── (full implementation)

Monitoring (/monitoring)
  └── (full implementation)
```

### ACTUAL Rendering Tree (What the UI shows — legacy):

```
Browser → http://localhost:5173/
  ↓
[STALE BUILD or CACHED RESPONSE from OLD App.tsx]
  └── Router (old version)
        └── Route "/"
              └── div.flex.flex-row
                    ├── Sidebar (legacy: components/Sidebar.tsx)
                    │     └── NavLinks: Trading Cockpit (/), Option Analytics (/option-analytics),
                    │                    Portfolio (/portfolio), AI Learning (/ai-learning),
                    │                    Backtesting (/backtesting), System Monitor (/monitoring)
                    └── main
                          └── Dashboard (legacy: components/Dashboard.tsx)
                                ├── KPICards (legacy)
                                ├── OrdersTable (legacy)
                                ├── LiveScanner (legacy)
                                └── NiftyCard + BankNiftyCard (legacy)
```

### Drift Summary:

| Element | Expected | Current Running | Difference |
|---------|----------|-----------------|------------|
| Root page | New TradingCockpit | Legacy Dashboard | **MISMATCH** |
| Sidebar | NavigationSidebar (AppShell) | Legacy Sidebar (components/) | **MISMATCH** |
| Routing | AppShell-based with Outlet | Inline layout per route | **MISMATCH** |
| Dark theme (#050A14) | Yes | White background (Tailwind bg-white) | **MISMATCH** |
| Architecture version | New (Phase B) | Legacy (original) | **MISMATCH** |

---

## Phase 12 — Folder Structure Audit

| Directory | Exists? | Contains | Imported In App.tsx? | Reachable? | Status |
|-----------|---------|----------|---------------------|------------|--------|
| `trading_cockpit/` | ✅ Yes | `TradingCockpit.tsx` + 8 widget directories + hooks + services | ✅ Yes (lazy import) | ✅ Via `/` | ✅ ACTIVE |
| `market_intelligence/` | ✅ Yes | `MarketIntelligencePage.tsx` + 8 component dirs + hooks | ✅ Yes (lazy import) | ✅ Via `/market` | ✅ ACTIVE |
| `opportunities/` | ✅ Yes | `OpportunitiesPage.tsx` + 3 component dirs + hooks | ✅ Yes (lazy import) | ✅ Via `/opportunities` | ✅ ACTIVE |
| `option_analytics/` | ✅ Yes | `OptionAnalyticsPage.tsx` + 8 component dirs + hooks + provider | ✅ Yes (lazy import) | ✅ Via `/options` | ✅ ACTIVE |
| `portfolio/` | ✅ Yes | `PortfolioPage.tsx` + 11 component dirs + hooks | ✅ Yes (lazy import) | ✅ Via `/portfolio` | ✅ ACTIVE |
| `ai_learning/` | ✅ Yes | `AILearningPage.tsx` + 9 component dirs + 8 hooks + services | ✅ Yes (lazy import) | ✅ Via `/learning` | ✅ ACTIVE |
| `backtesting/` | ✅ Yes | `BacktestingPage.tsx` + 7 component dirs + 10 hooks + provider | ✅ Yes (lazy import) | ✅ Via `/backtesting` | ✅ ACTIVE |
| `monitoring/` | ✅ Yes | `MonitoringPage.tsx` + components + hooks + provider | ✅ Yes (lazy import) | ✅ Via `/monitoring` | ✅ ACTIVE |
| `settings/` | ✅ Yes | `SettingsPage.tsx` | ✅ Yes (lazy import) | ✅ Via `/settings` | ✅ ACTIVE |
| `dashboard_v2/` | ✅ Yes | `DashboardV2.tsx` + 8 component dirs + 9 hooks + services | ❌ **NOT imported** | ❌ **Not reachable** | 💀 **ORPHANED** |
| `components/` (legacy) | ✅ Yes | `Dashboard.tsx`, `Sidebar.tsx`, `LiveScanner.tsx`, etc. | ❌ Not imported in current | ❌ Not reachable in new | 📄 Dead code |
| `layouts/` | ✅ Yes | `AppShell/` with `AppShell.tsx` + Navigation + Header + Footer | ✅ Yes | ✅ Active | ✅ ACTIVE |

---

## Phase 13 — Navigation Audit

### EXPECTED Navigation Flow (New Architecture):

```
NavigationSidebar
  └── NavLink to="/"
        └── Route path="/" element={<TradingCockpit />}
              └── useDashboardRefreshManager()
                    ├── Rendering all widgets
                    └── Each widget has own hooks → API → Backend

NavigationSidebar
  └── NavLink to="/market"
        └── Route path="/market" element={<MarketIntelligencePage />}
              └── Internal hooks → Market Intelligence services → Backend
```

### ACTUAL Navigation Flow (Legacy — what's displayed):

```
Legacy Sidebar (components/Sidebar.tsx)
  └── NavLink to="/"
        └── Route "/" (legacy)
              └── div: Sidebar + Dashboard
                    ├── Legacy Sidebar: Health checks → /api/v1/system/health
                    └── Dashboard:
                          ├── KPICards → /debug/dashboard (2s polling)
                          ├── OrdersTable → /debug/orders (2s polling)
                          ├── LiveScanner → /debug/scanner + SSE polling
                          │     └── useIndexStream → WebSocket index-stream
                          └── NiftyCard + BankNiftyCard → WebSocket + HTTP polling
```

### Broken Links in Legacy Sidebar:

| Legacy Link | Navigates To | Result |
|-------------|-------------|--------|
| Trading Cockpit | `/` | Works — renders legacy Dashboard |
| Option Analytics | `/option-analytics` | **Redirects** to `/options` (via LEGACY_REDIRECTS) — but legacy sidebar never registered this route, so it hits fallback → `/` |
| Portfolio | `/portfolio` | Works — renders PortfolioPage (new) |
| AI Learning | `/ai-learning` | **Redirects** to `/learning` (via LEGACY_REDIRECTS) — works |
| Backtesting | `/backtesting` | Works — renders BacktestingPage (new) |
| System Monitor | `/monitoring` | Works — renders MonitoringPage (new) |

---

## Phase 14 — Hook Investigation

| Hook | File | Used By | Status |
|------|------|---------|--------|
| `useIndexStream` | `hooks/useIndexStream.ts` | Legacy Dashboard components + dashboard_v2/Sidebar | 📄 Legacy (used by dead code) |
| `useScannerSseStream` | `hooks/useScannerSseStream.ts` | Legacy LiveScanner | 📄 Legacy |
| `useMarketStream` | `hooks/useMarketStream.ts` | Legacy AILearning | 📄 Legacy |
| `useDashboardRefreshManager` | `dashboard_v2/Hooks/useDashboardRefreshManager.ts` | TradingCockpit (new) + DashboardV2 (orphaned) | ✅ Active |
| `useDashboard` | `dashboard_v2/Hooks/useDashboard.ts` | DashboardV2 Header | 💀 Used by orphaned DashboardV2 |
| `useTradingCockpitStream` | `dashboard_v2/Hooks/useTradingCockpitStream.ts` | DashboardV2 BotLog + Latency + RecentTrades | 💀 Used by orphaned DashboardV2 |
| `usePortfolio` | `dashboard_v2/Hooks/usePortfolio.ts` | DashboardV2 RecentTrades | 💀 Used by orphaned DashboardV2 |
| `useBrokerStatus` | `dashboard_v2/Hooks/useBrokerStatus.ts` | dashboard_v2/Sidebar | 💀 Used by orphaned DashboardV2 |
| `useCurrentDecision` | `dashboard_v2/Hooks/useCurrentDecision.ts` | DashboardV2 CurrentDecisionCard | 💀 Used by orphaned DashboardV2 |
| `usePolling` | `dashboard_v2/Hooks/usePolling.ts` | DashboardV2 hooks | 💀 Used by orphaned DashboardV2 |

### Finding: All `dashboard_v2/Hooks/*` are used exclusively by the orphaned DashboardV2 component. TradingCockpit (new) uses `useDashboardRefreshManager` from dashboard_v2 for refresh orchestration, but renders its own widgets with their own internal data hooks.

---

## Phase 15 — Root Cause Analysis

### PRIMARY ROOT CAUSE: **Stale Build / Dev Server Cache**

The current `App.tsx` source code correctly implements the new architecture with:
- `AppShell` layout component (with `NavigationSidebar`, `GlobalHeader`, `StatusBar`, `DeveloperConsole`, `CommandPalette`)
- All 9 new pages registered as lazy-loaded routes
- `LEGACY_REDIRECTS` from old paths to new paths
- No imports from `components/Dashboard.tsx`, `components/Sidebar.tsx`, or legacy components

**If the dev server is running at `http://localhost:5173/` and showing the legacy UI, the build is stale.** The dev server needs to be restarted or the cache cleared.

### SECONDARY ROOT CAUSE: **DashboardV2 is Completely Orphaned**

Even if the new architecture renders correctly, `DashboardV2` (`/dashboard-v2/*`) is never mounted. It has its own independent routing via `dashboard_v2/routes.tsx` that defines sub-routes under `/dashboard-v2/*`, but App.tsx does not import or reference them. This is the "new architecture" that was supposed to replace the legacy, but it was never wired into the routing.

### TERTIARY ROOT CAUSE: **`moduleRegistry.tsx` in `config/` is a Stale Duplicate**

The file `frontend/src/config/moduleRegistry.tsx` duplicates the exact same lazy imports and routing logic that's already in `App.tsx`. This creates confusion about which file is the source of truth. `moduleRegistry.tsx` is NOT imported by `App.tsx` — it appears to be a pre-refactor artifact.

### FOURTH ROOT CAUSE: **Three Sidebars Cause Confusion**

The existence of three sidebar components (`components/Sidebar.tsx` legacy, `dashboard_v2/Sidebar/Sidebar.tsx` v2, `AppShell/Navigation/NavigationSidebar.tsx` new) makes it easy for the wrong sidebar to be rendered in a stale build.

---

## File-by-File Findings

### `frontend/src/App.tsx`
- **Purpose:** Application root — sets up routing, providers, and layout
- **Current behavior:** Correctly implements new architecture with AppShell + 9 routes
- **Expected behavior:** Same — it's already correct
- **Problem:** If the running application shows legacy UI, this file's changes are NOT being picked up by the dev server
- **Severity:** 🔴 CRITICAL — The source is correct but not reflected in the running app

### `frontend/src/components/Dashboard.tsx`
- **Purpose:** Legacy home page
- **Current behavior:** Not imported anywhere in current App.tsx
- **Expected behavior:** Should be removed or archived
- **Problem:** Dead code — exists but never used
- **Severity:** 🟡 LOW — Dead code, shouldn't affect production

### `frontend/src/components/Sidebar.tsx`
- **Purpose:** Legacy navigation sidebar
- **Current behavior:** Not imported anywhere in current App.tsx
- **Expected behavior:** Should be removed or archived
- **Problem:** Dead code — but uses stale nav paths (`/option-analytics`, `/ai-learning`) that don't match new architecture routes (`/options`, `/learning`)
- **Severity:** 🟡 LOW — Dead code, but could cause confusion during development

### `frontend/src/dashboard_v2/DashboardV2.tsx`
- **Purpose:** New Dashboard V2 layout
- **Current behavior:** Fully implemented with header, cards, bot log, latency, recent trades
- **Expected behavior:** Should be mountable from App.tsx routing
- **Problem:** **Never imported or mounted** — the `/dashboard-v2/*` routes in `dashboard_v2/routes.tsx` are never connected to App.tsx
- **Severity:** 🔴 CRITICAL — DashboardV2 is completely orphaned

### `frontend/src/dashboard_v2/routes.tsx`
- **Purpose:** DashboardV2 sub-routes
- **Current behavior:** Defines 8 sub-routes under `/dashboard-v2/*`
- **Expected behavior:** Should be imported by App.tsx
- **Problem:** Never imported by App.tsx
- **Severity:** 🔴 CRITICAL — Orphaned routing

### `frontend/src/config/moduleRegistry.tsx`
- **Purpose:** Centralized route/module registry
- **Current behavior:** Duplicates App.tsx routing logic
- **Expected behavior:** Should be either used as source of truth or removed
- **Problem:** Stale duplicate — App.tsx has its own routing that doesn't use this file
- **Severity:** 🟡 MEDIUM — Confusion about architecture authority

### `frontend/src/layouts/AppShell/Navigation/modules.tsx`
- **Purpose:** Navigation module definitions
- **Current behavior:** Defines 9 modules with correct paths (`/market`, `/options`, `/learning`)
- **Expected behavior:** Source of truth for navigation items
- **Problem:** None — this file is correct
- **Severity:** 🟢 PASS

### `frontend/src/layouts/AppShell/AppShell.tsx`
- **Purpose:** Application shell layout
- **Current behavior:** Renders NavigationSidebar + GlobalHeader + Outlet + StatusBar + DeveloperConsole + CommandPalette
- **Expected behavior:** Should wrap all pages
- **Problem:** None — this file is correct
- **Severity:** 🟢 PASS

### `frontend/src/dashboard_v2/Sidebar/Sidebar.tsx`
- **Purpose:** DashboardV2 right sidebar (status panel)
- **Current behavior:** Renders System Status, Market Status, Infrastructure panels with hooks
- **Expected behavior:** Same — but only renders when DashboardV2 is mounted
- **Problem:** Same as DashboardV2 — orphaned
- **Severity:** 🔴 CRITICAL — Orphaned with DashboardV2

### `docs/legacy_dashboard_ui.md`
- **Purpose:** Documentation of legacy UI architecture
- **Current behavior:** Documents OLD App.tsx with legacy routing
- **Expected behavior:** Should be archived or clearly marked as historical
- **Problem:** **Misleading** — it documents a version of App.tsx that no longer exists, potentially confusing developers about what should be running
- **Severity:** 🟡 MEDIUM — Documentation drift

---

## Dependency Graph

### CURRENT (Source Code):

```
App.tsx
  └── DashboardProvider (MarketStreamProvider)
        └── BrowserRouter
              └── Routes
                    └── Route (AppShell)
                          ├── NavigationSidebar
                          │     ├── modules.tsx (NAVIGATION_MODULES)
                          │     ├── NavigationSection
                          │     └── NavigationItem → NavLink
                          ├── GlobalHeader
                          ├── <Outlet /> (Page)
                          │     ├── TradingCockpit (/)
                          │     │     ├── useDashboardRefreshManager
                          │     │     ├── KPIBar
                          │     │     ├── CurrentDecisionCard
                          │     │     ├── WinningEdgePanel
                          │     │     ├── LiveScannerLeaderboard
                          │     │     ├── OpportunityQueue
                          │     │     ├── PortfolioSummary
                          │     │     ├── RecentExecutions (lazy)
                          │     │     ├── BotRunLog (lazy)
                          │     │     ├── AIReasoning (lazy)
                          │     │     └── SystemHealthRibbon (lazy)
                          │     ├── MarketIntelligencePage (/market)
                          │     ├── OpportunitiesPage (/opportunities)
                          │     ├── OptionAnalyticsPage (/options)
                          │     ├── PortfolioPage (/portfolio)
                          │     ├── AILearningPage (/learning)
                          │     ├── BacktestingPage (/backtesting)
                          │     ├── MonitoringPage (/monitoring)
                          │     └── SettingsPage (/settings)
                          ├── StatusBar
                          ├── DeveloperConsole
                          └── CommandPalette
```

### ACTUAL (Running — Legacy, Presumed Stale):

```
index.html (cached)
  └── main.tsx
        └── App.tsx (STALE VERSION — per docs/legacy_dashboard_ui.md)
              └── Router
                    └── Routes
                          ├── Route "/"
                          │     └── div
                          │           ├── Sidebar (legacy: components/Sidebar.tsx)
                          │           └── main
                          │                 └── Dashboard (components/Dashboard.tsx)
                          │                       ├── KPICards → /debug/dashboard (2s polling)
                          │                       ├── OrdersTable → /debug/orders (2s polling)
                          │                       ├── LiveScanner → /debug/scanner (2s polling)
                          │                       │     └── useScannerSseStream
                          │                       └── NiftyCard + BankNiftyCard
                          │                             └── useIndexStream (WebSocket + HTTP)
                          ├── Route "/dashboard-v2/*"
                          │     └── DashboardV2 (orphaned in new code)
                          ├── Route "/ai-learning"
                          │     └── div
                          │           ├── Sidebar (legacy)
                          │           └── main
                          │                 └── AILearning (legacy)
                          └── Route "*" → /dashboard-v2
```

---

## Missing Integrations

| Integration | Expected | Actual | Impact |
|-------------|----------|--------|--------|
| DashboardV2 routes mounted in App.tsx | Route path="/dashboard-v2/*" rendered | Not mounted | 💀 DashboardV2 unreachable |
| NavigationSidebar visible | Dark sidebar with grouped nav items | Legacy white sidebar shown | 🔴 Wrong sidebar |
| AppShell layout wrapping pages | Dark theme (#050A14) with header/footer | White background, no header/footer | 🔴 Wrong theme |
| GlobalHeader visible | Top bar with capital/PnL/market status | Not shown | 🔴 Missing header |
| StatusBar visible | Bottom status bar | Not shown | 🟡 Missing footer |
| DeveloperConsole accessible | Slide-out console | Not shown | 🟡 Missing debug tool |
| CommandPalette accessible | ⌘K command palette | Not shown | 🟢 Low impact |

---

## Dead Code (Should Be Removed/Archived)

| File | Reason |
|------|--------|
| `frontend/src/components/Dashboard.tsx` | Legacy home page — not used by current App.tsx |
| `frontend/src/components/Sidebar.tsx` | Legacy sidebar — uses stale paths |
| `frontend/src/components/AILearning.tsx` | Legacy AI learning page |
| `frontend/src/components/KPICards.tsx` | Legacy KPI cards |
| `frontend/src/components/OrdersTable.tsx` | Legacy orders table |
| `frontend/src/components/LiveScanner.tsx` | Legacy live scanner |
| `frontend/src/components/NiftyCard.tsx` | Legacy NIFTY card |
| `frontend/src/components/BankNiftyCard.tsx` | Legacy BANKNIFTY card |
| `frontend/src/components/IndexCard.tsx` | Legacy index card |
| `frontend/src/components/OptionChainTable.tsx` | Legacy option chain table |
| `frontend/src/components/MarketMonitor.tsx` | Legacy market monitor (never imported) |
| `frontend/src/components/MarketMonitorHeader.tsx` | Legacy monitor header (never imported) |
| `frontend/src/components/OptionChainMonitor.tsx` | Legacy option chain monitor (never imported) |
| `frontend/src/components/DiagnosticsPanel.tsx` | Legacy diagnostics panel (never imported) |
| `frontend/src/config/moduleRegistry.tsx` | Stale duplicate of App.tsx routing |
| `frontend/src/dashboard_v2/routes.tsx` | Orphaned routing (DashboardV2 not mounted) |
| `frontend/src/dashboard_v2/routes.ts` | Barrel export for orphaned routes |
| `frontend/hooks/useIndexStream.ts` | Legacy hook (only used by dead legacy components) |
| `frontend/hooks/useScannerSseStream.ts` | Legacy hook (only used by dead legacy components) |
| `frontend/hooks/useMarketStream.ts` | Legacy hook (only used by dead legacy components) |
| `frontend/hooks/useMarketMonitorData.ts` | Legacy hook (never imported) |

---

## Recommended Fix Order

| Priority | Issue | Action | File(s) | Impact |
|----------|-------|--------|---------|--------|
| 🔴 **P0** | Stale build/cache | Restart dev server: `npm run dev -- --force` or delete `node_modules/.vite/` | Dev environment | ✅ Fixes legacy UI showing |
| 🔴 **P0** | DashboardV2 orphaned | Mount DashboardV2 routes in App.tsx | `App.tsx` (+ import) | ✅ Makes DashboardV2 accessible |
| 🔴 **P1** | Legacy Sidebar nav paths wrong | Remove or update legacy components | `components/Sidebar.tsx` | ✅ Prevents stale nav |
| 🟡 **P2** | `moduleRegistry.tsx` duplicate | Remove or make App.tsx use it | `config/moduleRegistry.tsx` | ✅ Single source of truth |
| 🟡 **P2** | Legacy dead code cleanup | Archive/remove legacy components | `components/*` (legacy) | ✅ Reduces confusion |
| 🟡 **P3** | `docs/legacy_dashboard_ui.md` misleading | Mark as historical/archived | `docs/legacy_dashboard_ui.md` | ✅ Clear documentation |
| 🟢 **P4** | `API_MAPPING.md` TODO entries | Implement API mappings | `dashboard_v2/API_MAPPING.md` | ✅ Full data integration |
| 🟢 **P4** | DashboardV2 hooks shared with TradingCockpit | Decouple or document dependency | `dashboard_v2/Hooks/*` | ✅ Clear architecture |

---

## Conclusion

**The primary reason the legacy home page is still displayed is a STALE BUILD/CACHE issue.** The current `App.tsx` source code correctly implements the new architecture with `AppShell`, `NavigationSidebar`, and 9 lazy-loaded page routes. However, if the Vite dev server was started before these changes were made, or if the browser has cached the old JavaScript bundle, the legacy version of `App.tsx` (which renders `components/Sidebar.tsx` + `components/Dashboard.tsx` at `/`) will continue to be served.

**The secondary issue is that DashboardV2 is completely orphaned** — it has its own independent routing at `/dashboard-v2/*` but is never imported or mounted by App.tsx. Even if the new architecture renders correctly, DashboardV2 will not be accessible.

**To resolve:**
1. Restart the Vite dev server with `npx vite --force` to clear the cache
2. Hard refresh the browser (`Ctrl+F5` / `Cmd+Shift+R`)
3. If the new architecture still doesn't appear, verify that `frontend/src/App.tsx` is the file being compiled (check for any build overrides)
4. Once the new architecture is visible, wire DashboardV2 into App.tsx routing to make it accessible

