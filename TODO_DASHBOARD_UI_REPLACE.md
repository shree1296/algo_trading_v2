# Dashboard UI Replacement — new-ui.md look, backend-wired

## Scope (approved)
Replace ONLY the 3 rows of the Dashboard page:
1. KPI row (`KpiCardsRow`)
2. Trading Objective (`TradingObjectiveSection`) — hero (context | pipeline | objectives, stats, bottom panels)
3. Active Opportunity Pool (`ActiveOpportunityPool`)

**Do NOT**:
- Touch global header / footer (AppShell).
- Touch backend.
- Add hardcoded/mock values — reuse existing backend widget hooks.

## Steps
- [x] 1. Create `Dashboard/types/dashboard.types.ts` (new-ui.md aggregated data shape)
- [x] 2. Create `Dashboard/hooks/useDashboard.ts` — aggregation over existing backend widget hooks (no hardcoded values, N/A fallbacks)
- [x] 3. Create `Dashboard/providers/DashboardDataProvider.tsx` — page-scoped provider exposing useDashboardContext
- [x] 4. Create presentational components under `Dashboard/components/` (Icon, ScoreRing, MiniSparkline, KpiCard, KpiCardsRow, SessionClock, KeyObjectives, PipelineStatus, LeftContextPanel, CapitalProgressBar, StatsRow, CapitalStatus, AIInsights, RealTimeHealthPanel, SessionInfoPanel, AiInsightsPanel, TradingObjectiveSection, ActiveOpportunityPool)
- [x] 5. Replace `Dashboard/styles/dashboard.css` with new-ui.md Bloomberg-style CSS (adapt to avoid breaking global shell)
- [x] 6. Rewrite `pages/Dashboard/DashboardPage.tsx` to compose the 3 sections with the new provider
- [x] 7. Verify: rg.exe no hardcoded/mock values; npx tsc -b --noEmit; npm run build
