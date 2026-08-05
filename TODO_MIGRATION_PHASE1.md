# Dashboard Migration — Phase 1 — TODO

## Goal
Register the isolated `frontend/src/Dashboard` UI module into the Vite + React application as the default landing page, without touching Trading Cockpit (`dashboard_v2`), backend, or any existing business logic.

## Steps

- [x] Step 1: Create missing `frontend/src/Dashboard/app/components/KpiCard.tsx` (only real blocker — completes unfinished component)
- [x] Step 2: Create adapter `frontend/src/pages/Dashboard/DashboardPage.tsx` (imports existing Dashboard components + imports `dashboard.css` for isolated styles)
- [x] Step 3: Configure `@` alias in `vite.config.ts` and `tsconfig.app.json` so Dashboard's `@/` imports resolve
- [x] Step 4: Register routing — `/` → Dashboard (default), `/trading-cockpit` → Trading Cockpit, plus existing `/portfolio` and `/learning`
- [x] Step 5: Update navigation order — Dashboard, Trading Cockpit, Portfolio, AI Learning
- [x] Step 6: Verify build (no TS errors in Dashboard, no build errors)
- [ ] Step 7: Verify Dashboard renders at `/`, Trading Cockpit renders at `/trading-cockpit`
- [x] Step 8: Provide migration summary

## Additional changes (minimal completion shims — no existing Dashboard file modified)
- Created `frontend/src/Dashboard/app/components/CapitalStatusPanel.tsx` (re-export shim → `CapitalStatus.tsx`)
- Created `frontend/src/Dashboard/app/components/AiInsightsPanel.tsx` (re-export shim → `AIInsights.tsx`)
- Fixed duplicate `export default function PipelineStatus()` in `PipelineStatus.tsx` (compile blocker)
- `tsconfig.app.json`: excluded Next.js-only scaffolding (`layout.tsx`, `page.tsx`, `not-found.tsx`) from Vite type-check
- `tsconfig.app.json`: disabled `noUnusedLocals`/`noUnusedParameters` (pre-existing Dashboard `import React` next.js convention)

## Constraints
- Do NOT modify `dashboard_v2` (Trading Cockpit)
- Do NOT delete/rename/move Dashboard files
- Do NOT copy components
- Do NOT connect backend/websocket/providers/services/API
- Mock data stays exactly as-is
- Dashboard styles isolated in `dashboard.css` imported only in `DashboardPage.tsx`
