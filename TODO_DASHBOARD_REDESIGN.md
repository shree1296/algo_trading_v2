# PRODUCTION DASHBOARD REDESIGN — TODO

## Final Scope
FIVE production pages remain:
1. Dashboard (`/`)
2. Portfolio (`/portfolio`)
3. AI Learning (`/learning`)
4. Backtesting (`/backtesting`)
5. Market Intelligence (`/market`)

Everything else is deleted.

## Migration Steps

### Phase 1 — Migrate shared generic primitives to `shared/`
1. `dashboard_v2/Hooks/usePolling.ts` → `shared/hooks/usePolling.ts`
2. `dashboard_v2/Hooks/useDashboardRefreshManager.ts` → `shared/hooks/useDashboardRefreshManager.ts`
3. `dashboard_v2/Hooks/useDashboard.ts` → `shared/hooks/useDashboard.ts` (uses shared usePolling)
4. `dashboard_v2/Hooks/useBrokerStatus.ts` → `shared/hooks/useBrokerStatus.ts`
5. `dashboard_v2/Services/dashboardApi.ts` → `shared/services/dashboardApi.ts` (keep only getDashboardHeader + getDashboardBrokerStatus)
6. `dashboard_v2/Types/Market.ts` (MarketStatusPayload) → `shared/types/dashboard.ts`
7. `monitoring/hooks/useWebSocketStatus.ts` → `shared/hooks/useWebSocketStatus.ts`
8. `monitoring/services/monitoringApi.ts` (getWebSocketStatus only) → `shared/services/monitoringApi.ts`
9. `monitoring/types/websocket.ts` → `shared/types/websocket.ts`

### Phase 2 — Update imports in kept files
10. `shared/providers/DashboardProvider.tsx` — use shared useDashboardRefreshManager
11. `layouts/AppShell/Header/useHeaderMetrics.ts` — shared useDashboard, useBrokerStatus, useWebSocketStatus
12. `layouts/AppShell/Footer/StatusBar.tsx` — shared useBrokerStatus
13. `portfolio/hooks/usePortfolioPolling.ts` — shared usePolling
14. `market_intelligence/hooks/*` (9 files) — shared usePolling

### Phase 3 — Routing & Navigation ✅
15. `App.tsx` — only Dashboard, Portfolio, Learning, Backtesting, Market ✅
16. `config/moduleRegistry.tsx` — trim ✅
17. `layouts/AppShell/Navigation/modules.tsx` — only 5 production modules ✅
18. DeveloperConsole — remove cockpit/current-decision endpoint ✅
19. Kept pages nav buttons → point to kept pages ✅

### Phase 4 — Delete removed modules ✅
20. Delete `frontend/src/dashboard_v2/` ✅
21. Delete `frontend/src/backtesting/` ✅ (kept — production page)
22. Delete `frontend/src/ai_learning/` ✅ (kept — production page)
23. Delete `frontend/src/opportunities/` ✅
24. Delete `frontend/src/option_analytics/` ✅
25. Delete `frontend/src/monitoring/` ✅
26. Delete `frontend/src/settings/` ✅
27. Delete `frontend/src/components/` ✅
28. Delete `frontend/src/hooks/` ✅
29. Delete `frontend/src/pages/` (except Dashboard/DashboardPage.tsx) ✅
30. Delete `frontend/src/shared/utils/executionLogHelpers.ts` ✅
31. Delete `shared/types/feed.ts`, `instrument.ts`, `widget-state.ts` if unused; keep what MarketStreamProvider needs ✅

### Phase 5 — Dashboard module cleanup ✅
32. Create `Dashboard/components/AppNav.tsx` (handled — AppShell GlobalHeader provides nav) ✅
33. Remove dead Next.js scaffolding files ✅
34. Remove placeholder/unused Dashboard files ✅ (empty dirs + unused assets removed)

### Phase 6 — Remove hardcoded/mock data ✅
35. Replace hardcoded/mock data in Dashboard components with backend-driven widgets ✅
36. Create `Dashboard/widgets/` — one dir per widget (types.ts, {widget}Api.ts, use{widget}Hook.ts, Component.tsx) ✅
37. Convert `Dashboard/app/components/*` to thin re-export shims pointing to widget components ✅
38. Wire widgets to backend: opportunities/summary, scanner/status|candidates, current-decision, dashboard/header, monitoring/runtime|health ✅
39. Remove dead `BOTLOG_WS_URL` + `STALE_AFTER_MS` constants from MarketStreamProvider ✅
40. Zero mock-data arrays remain in Dashboard (only static config primitives like KeyObjectives) ✅

### Phase 7 — Backend API cleanup (only if no consumers)
37. Identify backend endpoints used only by removed modules — (deferred; core engines preserved per requirements)
38. Remove orphaned backend routers/services — (deferred; shared APIs preserved)

### Phase 8 — Verification ✅
39. `rg.exe` — zero references to deleted modules ✅
40. `cd frontend && npx tsc -b` ✅
41. `cd frontend && npm run build` ✅
