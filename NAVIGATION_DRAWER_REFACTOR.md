# NAVIGATION DRAWER REFACTOR

## Objective
Relocate the permanent left sidebar navigation into a floating drawer that opens/closes via the existing ☰ (expand) icon in the Global Header. The Global Header remains **100% unchanged** — only the ☰ button's *behavior* changes (it now toggles the navigation drawer instead of collapsing the sidebar).

This is a **navigation relocation only**. No backend, API, provider, store, business logic, dashboard, trading cockpit, portfolio, AI learning, or routing logic was modified.

---

## Sidebar Component Reused
The existing `NavigationSidebar` component is **reused** inside the drawer — **not recreated, not duplicated**.

- **Single navigation source:** `NavigationSidebar` continues to render `getModulesByGroup()` from `frontend/src/layouts/AppShell/Navigation/modules.tsx` (the one `NAVIGATION_MODULES` array).
- **Icons, labels, groups, badges, active state, routing, permissions** are all preserved exactly as before.
- The internal collapse toggle button was removed (not needed inside a drawer); the drawer always renders the sidebar in **expanded** mode so all menu items, group headers, and badges are visible.

---

## Files Modified

| File | Change |
|------|--------|
| `frontend/src/layouts/AppShell/AppShell.tsx` | Removed permanent `<NavigationSidebar />`; mounted `<NavigationDrawer />` once at the root. Content area now spans full width. |
| `frontend/src/layouts/AppShell/context/ShellContext.tsx` | Added dedicated `navigationDrawerOpen` state + `setNavigationDrawerOpen` action. Repurposed `toggleSidebar()` internally to toggle `navigationDrawerOpen`. Added ESC handling to close the drawer. |
| `frontend/src/layouts/AppShell/Navigation/NavigationSidebar.tsx` | Accepts a `collapsed` prop (defaults to expanded). Removed internal collapse toggle button. All content preserved. |
| `frontend/src/layouts/AppShell/Footer/StatusBar.tsx` | Removed `sidebarCollapsed`-dependent left padding. Status bar now spans full width with no sidebar offset. |

## Files Created

| File | Purpose |
|------|---------|
| `frontend/src/layouts/AppShell/Navigation/NavigationDrawer.tsx` | Floating left drawer container. Hosts the reused `NavigationSidebar`. Handles focus trap, ESC, outside-click, nav-select close, and route-change close. |
| `frontend/src/layouts/AppShell/Navigation/NavigationDrawer.module.css` | Drawer + backdrop styling. GPU-only animations. Responsive widths. |

---

## Layout Changes
- **Permanent sidebar removed** from the main layout.
- **No reserved width** — the sidebar's `220px`/`52px` reserved flex-shrink-0 width is gone.
- **No left margins/padding** introduced for the sidebar (StatusBar padding normalized to `0 12px`).
- **Content area expands** into the reclaimed space automatically via `flex: 1` on the main column. The Dashboard and Trading Cockpit become wider automatically.

---

## Drawer Behavior
- **☰ opens** the drawer (slides in from the left).
- **☰ closes** the drawer (toggles).
- **Esc** closes the drawer.
- **Click outside** (backdrop) closes the drawer.
- **Selecting a navigation item** closes the drawer.
- **Route change** closes the drawer (covers the case where the target route is already active).
- **Preserves current route highlighting** via the existing `NavLink` active-state logic.

### Drawer Animation
GPU-friendly only:
- `transform: translateX(-100%)` → `translateX(0)`
- `opacity` (backdrop)
- `will-change: transform`
- Duration: **200ms**, `ease-in-out`
- **No width animations. No layout reflows.**

---

## Drawer Styling
- **Background:** `#0B1220` (same as existing dashboard panels).
- **Border:** `1px solid #1E293B` (same border color used across the app).
- **Border radius:** `14px` on the right edge (12–16px range) — desktop/tablet.
- **Shadow:** `8px 0 32px rgba(0,0,0,0.45)` — modern floating panel.
- **Backdrop:** `rgba(2,6,16,0.55)` with `backdrop-filter: blur(3px)`.
- Designed to feel like part of the trading platform, not a mobile menu.

---

## Responsive Behavior
- **Desktop:** floating left drawer, `300px` (with `max-width: calc(100vw - 24px)`).
- **Tablet (≤900px):** floating left drawer, `260px`.
- **Mobile (≤640px):** full-width drawer, `border-radius: 0`.

---

## Accessibility Checklist
- [x] **ESC closes drawer** — handled in both `ShellContext` global handler and `NavigationDrawer` local key handler.
- [x] **Focus trap while open** — Tab cycles within drawer; shift+tab wraps; Home/End supported.
- [x] **Keyboard navigation** — ArrowUp/ArrowDown navigate focusable nav links.
- [x] **Enter activates selected item** — native `<NavLink>` behavior (links are focusable and activated by Enter/Space).
- [x] **ARIA labels** — drawer has `role="dialog"`, `aria-label="Navigation menu"`, `aria-modal="true"`, `aria-hidden`; backdrop has `aria-hidden="true"`.
- [x] **Body scroll locked** while drawer is open.
- [x] Initial focus moved to first focusable element on open.

> Note: The ☰ toggle button in the Global Header was left unchanged (its existing `title` describes expand/collapse). The task constrained the header to remain 100% unchanged, so no ARIA attribute was added to that button.

---

## Performance Impact
- **Mounts only once** — `NavigationDrawer` is always in the DOM (hidden via `translateX`), so it never remounts.
- **Reuses the existing sidebar component** — no duplicate navigation state.
- **Single navigation source** — `NAVIGATION_MODULES` drives drawer, sidebar, command palette, and routes.
- **No unnecessary re-renders** — opening/closing only toggles a boolean + CSS class; no page re-render.
- **GPU-only animation** — transform/opacity do not trigger layout reflow.
- **Preserves lazy-loaded page behavior** — the drawer is a sibling overlay; page components in `<Outlet />` are untouched.

---

## Build Verification
A targeted `tsc --noEmit` check confirms **all refactor files compile with zero type errors**:

| Refactor file | Status |
|---------------|--------|
| `AppShell.tsx` | ✅ |
| `NavigationDrawer.tsx` | ✅ |
| `NavigationSidebar.tsx` | ✅ |
| `ShellContext.tsx` | ✅ |
| `StatusBar.tsx` | ✅ |

The full `npm run build` reports **16 pre-existing type errors** — all in unrelated modules that were **not** touched by this refactor (`LiveScanner.tsx`, `OptionChainMonitor.tsx`, `BotLog.tsx`, `OptionChainTable.tsx`, `DashboardV2.tsx`, `usePolling.ts`, `PortfolioPositions.tsx`, `ScannerCockpit.tsx`). These are independent of the navigation drawer work.

---

## Final Validation
- ✅ **Global Header visually unchanged** — logo, ☰ icon, market status, NIFTY/BANKNIFTY, connection indicators, clock, user actions, theme controls all preserved exactly.
- ✅ **☰ opens/closes the navigation drawer** — `toggleSidebar()` now drives `navigationDrawerOpen`.
- ✅ **Permanent sidebar removed** — no `<NavigationSidebar />` in the layout; only `<NavigationDrawer />`.
- ✅ **Dashboard gains reclaimed width** — sidebar width removed; content expands via `flex: 1`.
- ✅ **All navigation links continue to work** — the same `NavLink`/`NAVIGATION_MODULES` config drives the drawer.
- ✅ **No backend or application logic changed** — only layout/UI shell files touched.
- ✅ **Routing unchanged** — no route definitions added/removed; drawer reuses existing navigation config.
