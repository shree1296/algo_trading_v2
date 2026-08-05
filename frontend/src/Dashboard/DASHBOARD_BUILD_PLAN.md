# Dashboard Build Plan

## Folder structure
- components/
- hooks/
- services/
- providers/
- types/
- utils/
- styles/
- mock/

## Component hierarchy
- DashboardPage
  - DashboardHeader
  - TopSummaryCards
  - LiveTradingObjective
  - PipelineStatus
  - TradingObjectiveStats
  - CapitalStatus
  - AIInsights
  - RuntimeHealth
  - SessionInfo
  - ActiveOpportunityPool
  - OpportunityTable
  - OpportunityDetails
  - OpportunityFilters
  - QuickActions
  - BottomStatusBar

## Future data flow
- Providers will hold dashboard state.
- Services will expose placeholder data accessors.
- Hooks will provide component-level state access.
- Utilities will shape and format data for presentation.

## Provider hierarchy
- DashboardProvider
  - OpportunityProvider
  - TradingObjectiveProvider

## Planned API endpoints
- /api/v1/dashboard/summary
- /api/v1/dashboard/runtime
- /api/v1/dashboard/opportunities
- /api/v1/dashboard/pipeline

## Planned WebSocket streams
- dashboard:summary
- dashboard:opportunities
- dashboard:runtime

## Migration phases
1. Scaffold isolated module.
2. Add static placeholders and structure.
3. Introduce typed mock data.
4. Connect providers and hooks.
5. Wire UI and future backend contracts.
