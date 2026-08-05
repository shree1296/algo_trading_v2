# TODO — Dashboard Assembly (Phase 1) + UI Refinement (Phase 2)

## Phase 1: Dashboard Assembly ✅
- [x] Discover all existing Dashboard components (search `frontend/src/Dashboard`)
- [x] Analyze missing CSS classes / theme variables
- [x] Add missing theme variables + semantic classes + animations to `styles/dashboard.css`
- [x] Restructure `DashboardPage.tsx` to assemble the "Romala's AI Trading" hero
- [x] Wrap `TradingObjectiveSection` + `StatsRow` + `BottomPanels` in ONE production card
- [x] Vite build passes (✓ built in 1.25s)

## Phase 2: UI Refinement (compact, Bloomberg-style)
- [ ] TASK 1 — Reduce KPI Row height (~25–30% less vertical footprint)
- [ ] TASK 2 — Remove duplicate outer hero header ("ROMALA'S AI TRADING" / LIVE)
- [ ] TASK 3 — Rename hero to "ROMALA'S LIVE AI TRADING"
- [ ] TASK 4 — Re-layout hero so Trading Context / Pipeline / Key Objectives / 7 Stats / Capital / AI Insights / Health / Session all fit in ONE viewport
- [ ] Spacing: reduce vertical margins, padding, gaps, line-heights (~15–20% more density)
- [ ] Typography: slightly reduce section headings/labels/secondary text
- [ ] Pipeline: compress horizontal spacing, shorten connectors, smaller circles
- [ ] Stats Row: reduce card height, keep sparklines, reduce padding
- [ ] Capital Status / Runtime Health / Session Info: reduce whitespace, align values
- [ ] Keep animations (hover glow, pulse, fade) GPU accelerated
- [ ] Responsive: no overflow, no horizontal scroll, no clipped text

## Validation
- [ ] Vite build passes after refinement
- [ ] No TS errors / console errors
- [ ] Hero fits in one desktop viewport

## Deliverables
- [ ] Updated `dashboard.css`
- [ ] Updated Dashboard assembly (DashboardPage.tsx)
- [ ] `DASHBOARD_UI_REFINEMENT_REPORT.md`
