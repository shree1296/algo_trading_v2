# TODO — UI Refinement (Pixel-Perfect Layout Pass)

Layout-only. NO backend, hooks, providers, data, business logic, or component-hierarchy changes.

## Global CSS (dashboard.css)
- [ ] Border radius 14px → 12px
- [ ] Section/grid gaps 12px → 10px; inner padding 12px → 10px
- [ ] `.text-2xs` 10px → 9px, line-height 1.3 → 1.2
- [ ] `.live-badge` padding 2px/8px → 1px/6px; font 10 → 9px
- [ ] `.stat-mini-card` target height ~78px → ~74px
- [ ] Normalize spacing scale (4/8/12/16/20/24)

## Section 1 — Header (TradingObjectiveSection)
- [ ] Reduce header padding (py-2 → py-1.5, gap-3 → gap-2)
- [ ] Smaller badge

## Section 2 — Three-column layout (~220px)
- [ ] Left (LeftContextPanel): py-2.5 → py-1.5, space-y-2 → space-y-1, tighter rows
- [ ] Center (PipelineStatus): circle 32px, icons 16px, connector -20%, tighter spacing
- [ ] Right (KeyObjectives): py-2.5 → py-1.5, space-y-1.5 → space-y-1, tighter leading

## Section 3 — Statistics cards (~74px)
- [ ] Compact stat cards, sparkline slightly shorter

## Section 4 — Bottom cards
- [ ] Capital progress bar 8px → 5px
- [ ] Equal heights across all four cards

## Top KPI cards
- [ ] gap-3 → gap-2; padding 9/12 → 7/10; height 72 → 60; icon 30 → 26

## Animations
- [ ] Preserve all (hover glow, live pulse, fade)

## Validation
- [ ] `npx vite build` passes (zero TS errors)

## Deliverable
- [ ] `UI_REFINEMENT_REPORT.md`
