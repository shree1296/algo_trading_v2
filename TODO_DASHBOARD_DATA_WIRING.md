# PHASE 2 — DASHBOARD DATA WIRING (Zero Mock Data)

## Scope
Dashboard page only. Preserve visual design exactly. Replace all mock data with
real backend API calls. Per-widget architecture: Component / Hook / Service / Types.

## Widgets & API Ownership
| Widget | Existing Component | API Owner |
|---|---|---|
| KpiCards | KpiCardsRow + KpiCard | GET /api/v1/opportunities/summary |
| StatsRow | StatsRow + MiniSparkline | GET /api/v1/scanner/status + /scanner/runtime |
| TradingObjective | LeftContextPanel | GET /api/v1/market/regime + /current-decision |
| PipelineStatus | PipelineStatus | GET /api/v1/scanner/status + /current-decision |
| OpportunityPool | ActiveOpportunityPool | GET /api/v1/opportunities + /opportunities/summary |
| CapitalStatus | CapitalStatus | GET /api/v2/portfolio/capital |
| AIInsights | AIInsights | GET /api/v2/portfolio/insights |
| RealTimeHealth | RealTimeHealthPanel | GET /api/v1/monitoring/runtime |
| SessionInfo | SessionInfoPanel + SessionClock | GET /api/v1/dashboard/header |

## Steps
1. Create widget folder structure under frontend/src/Dashboard/widgets/
2. Create types/ for each widget endpoint
3. Create services/ (axios API callers only)
4. Create hooks/ (thin wrappers around shared usePolling)
5. Rewrite each dashboard component to consume its hook
6. Render Loading / Error / N/A per widget independently
7. Remove all hardcoded arrays and fake values
8. Verify: rg no hardcoded values, tsc -b, npm run build

