# Dashboard V2 (Frontend) - Implementation TODO

## Constraints (non-negotiable)
- Dashboard V2 must be **completely isolated** under `frontend/src/dashboard_v2/`.
- Do **not** modify or delete existing dashboard files/components.
- No trading calculations in React. Frontend only renders backend payloads.
- Read-only backend usage:
  - Only GET APIs + SSE + WebSocket
  - No POST unless explicitly required for placing orders (currently not required for this build)
- Widget independence: if one widget fails, others continue.
- API adapter layer: React components never call Axios directly.
  - Component → Hook → Service → Axios
- Centralized polling: only one scheduler dispatches refreshes (Market/Scanner/Portfolio/Prediction/Orders).
- Reusable card framework: all panels inherit `DashboardCard`.
- Shared theme file: no repeated Tailwind literals for colors/typography; use one theme module.
- Backend mapping document: `frontend/src/dashboard_v2/API_MAPPING.md` must be kept updated.
- TODO placeholders only: if endpoint missing, add TODO with expected payload shape; do not fabricate behavior.
- No duplicate interfaces: shared models live once in `Types/`.

## Steps
- [ ] Step 0: Create folder hierarchy directly under `frontend/src/dashboard_v2/` (no `src/src`).
- [ ] Step 1: Implement `DashboardV2.tsx`, `routes.ts`, `index.ts`.
- [ ] Step 2: Create shared theme + utilities.
- [ ] Step 3: Create reusable `Common/DashboardCard.tsx` + skeletons.
- [ ] Step 4: Implement services (Axios wrappers only) under `Services/`.
- [ ] Step 5: Implement TypeScript payload types under `Types/`.
- [ ] Step 6: Implement hooks under `Hooks/` using React Query.
- [ ] Step 7: Implement widgets per required hierarchy:
  - Header, CurrentDecision, WinningEdge, Portfolio
  - DiscoveryPipeline (animated, clickable, modal)
  - PredictionPipeline (animated + learning progress)
  - BotLog (streaming, max 500)
  - RecentTrades (sortable)
  - Watchlist (scrollable cards + action)
  - Orders (live statuses)
  - Sidebar + Navigation (nested routes)
  - Charts (reusable chart components, lazy loaded)
- [ ] Step 8: Centralized refresh manager to coordinate polling intervals.
- [ ] Step 9: Update `API_MAPPING.md` with widget endpoint→backend file mapping + payload shapes.
- [ ] Step 10: Run `npm run lint` and `npm run build` in `frontend/`.

