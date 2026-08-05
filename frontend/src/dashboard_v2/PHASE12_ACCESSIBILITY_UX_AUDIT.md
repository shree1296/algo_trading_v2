# Phase 12 — Accessibility & UX Audit (Enterprise Review)

> **Date:** 2025-01-XX  
> **Scope:** Dashboard V2 — all widgets, shared infrastructure, typography, theme, spacing, badges, tables, cards, loading/empty/error states, keyboard interaction  
> **Methodology:** Static analysis of source code. No browser DevTools accessibility audit collected (required for final verification).  

---

## 1. Color Contrast

### Background Color Analysis

Dashboard background is `#050A14` (very dark navy). Text colors:

| Token | Hex | Against `#050A14` | WCAG AA (4.5:1) | WCAG AAA (7:1) |
|---|---|---|---|---|
| `COLOR_TEXT` (primary) | `#F8FAFC` | ~16.1:1 | ✅ Pass | ✅ Pass |
| `COLOR_TEXT_PRIMARY` | `#E2E8F0` | ~13.9:1 | ✅ Pass | ✅ Pass |
| `COLOR_TEXT_SECONDARY` | `#CBD5E1` | ~11.5:1 | ✅ Pass | ✅ Pass |
| `COLOR_TEXT_WHITE` | `#FFFFFF` | ~18.5:1 | ✅ Pass | ✅ Pass |
| `COLOR_MUTED` | `#94A3B8` | ~6.3:1 | ✅ Pass | ❌ Fail AAA |
| `COLOR_DISABLED` | `#64748B` | ~3.8:1 | ❌ Fail AA | ❌ Fail AAA |

### Against Card Background (`#11151C`)

| Token | Hex | Ratio | WCAG AA |
|---|---|---|---|
| `COLOR_TEXT_PRIMARY` | `#E2E8F0` | ~11.2:1 | ✅ |
| `COLOR_MUTED` | `#94A3B8` | ~5.1:1 | ✅ |
| `COLOR_DISABLED` | `#64748B` | ~3.1:1 | ❌ **Fail AA** |

### Status Colors Against `#050A14`

| Color | Hex | Ratio | WCAG AA |
|---|---|---|---|
| `COLOR_SUCCESS` | `#22C55E` | ~5.9:1 | ✅ |
| `COLOR_DANGER` | `#EF4444` | ~5.2:1 | ✅ |
| `COLOR_WARNING` | `#F59E0B` | ~5.5:1 | ✅ |

### Findings

| Issue | Location | Severity | Recommendation |
|---|---|---|---|
| `COLOR_DISABLED` (`#64748B`) fails WCAG AA against both backgrounds | Used in loading states and empty states — PortfolioCard Metric, BrokerConnectionCard MetricBlock, SkeletonCard | **Medium** | Lighten to `#94A3B8` (same as MUTED, passes AA) or keep for disabled-only elements where reduced contrast is acceptable. |
| `COLOR_MUTED` (`#94A3B8`) fails WCAG AAA | Used for labels, subtitles, secondary text | **Low** | Not required for non-essential text. Acceptable for secondary information. |

---

## 2. Typography

### Font Sizes

| Token | px | Uses | Readability at 1920px |
|---|---|---|---|
| `FONT_SIZE_XS` | 8px | Table headers, latency badges, timestamps, metric labels | ⚠️ **Very small** — acceptable for dense data only |
| `FONT_SIZE_SM` | 9px | Metric values, status text, pipeline names | ⚠️ **Small** — acceptable for data-dense widgets |
| `FONT_SIZE_MD` | 10px | Widget titles, metric values, table data | ✅ Acceptable |
| `FONT_SIZE_LG` | 11px | Large metric values, empty state messages | ✅ Good |
| `FONT_SIZE_XL` | 14px | WinningEdge metric values, primary display values | ✅ Good |
| `FONT_SIZE_2XL` | 16px | Signal badge text (CurrentDecision) | ✅ Good |

### Readability by Viewport

| Viewport | 8px Readability | 9px Readability | 10px Readability |
|---|---|---|---|
| **1024px** (laptop) | ❌ Too small | ⚠️ Marginal | ✅ |
| **1366px** (standard laptop) | ⚠️ Marginal | ✅ | ✅ |
| **1920px** (desktop) | ✅ | ✅ | ✅ |
| **2560px** (QHD) | ✅ | ✅ | ✅ |
| **3840px** (4K) | ❌ **Too small** if no scaling | ⚠️ Marginal if no scaling | ✅ With 150% scaling |

### Findings

| Issue | Location | Severity | Recommendation |
|---|---|---|---|
| 8px font size (`FONT_SIZE_XS`) used extensively | Table headers, metric labels, timestamps, badges | **Medium** | Consider bumping to 9px minimum. At 4K without scaling, 8px is illegible. |
| No responsive font scaling | All widgets | **Low** | Enterprise dashboard at 4K should consider `clamp()` or CSS `rem` scaling for text. |
| Font family `'JetBrains Mono', Consolas, monospace` used for data | Tables, latency, timeline | ✅ Good | Monospace for data is correct for alignment. |

---

## 3. Responsive Scaling

### Current Behavior

| Breakpoint | Cards | Table | Layout |
|---|---|---|---|
| > 1600px | 3-col top, 3-col bottom | Full width | `grid-template-rows: 300px 1fr` |
| 1366px | 3-col top, 3-col bottom | Full width | `grid-template-rows: 240px 1fr` |
| 1100px | **1-col stack** | Full width | Auto rows, scroll |
| < 1100px | 1-col stack | Full width | Auto rows, scroll |

### Findings

| Issue | Location | Severity | Recommendation |
|---|---|---|---|
| Bottom row has fixed-width column for Latency: `max-width: 240px` | `DashboardV2FirstViewport.module.css` line `.bottomRow > .panelWrapper:nth-child(2)` | **Low** | At 1100px breakpoint, this becomes a full-width column, which is correct. |
| No 4K-specific breakpoint | `DashboardV2FirstViewport.module.css` | **Medium** | Add `@media (min-width: 2560px)` scaling for larger text/spacing. |
| No minimum width for metric grids | PortfolioCard, BrokerConnectionCard | **Low** | At very narrow widths (< 400px), 4-column grids with 8px labels become illegible. Add `min-width` on grid items. |
| CSS grid in `mainInner` uses fixed pixel row heights | `260px` and `240px` at 1366px | **Medium** | This forces the top row to a fixed height. If content grows, it overflows. Consider `minmax(260px, auto)` or a percentage-based approach. |

---

## 4. Keyboard Accessibility

### Audit (Static Analysis)

| Component | Tab Order | Focus Visible | Keyboard Activation | Escape Handling |
|---|---|---|---|---|
| **WidgetContainer** | N/A (section) | N/A | N/A | N/A |
| **CurrentDecisionCard** | No interactive elements | N/A | N/A | N/A |
| **WinningEdgeCard** | No interactive elements | N/A | N/A | N/A |
| **PortfolioCard** | No interactive elements | N/A | N/A | N/A |
| **BrokerConnectionCard** | No interactive elements | N/A | N/A | N/A |
| **BotLog** | No interactive elements | N/A | N/A | N/A |
| **Latency** | No interactive elements | N/A | N/A | N/A |
| **RecentTrades** | ✅ Rows are `<button>` elements | ❌ **No focus styles** | ✅ `onClick` handler | ❌ **No Escape handling** |
| **OptionChainTable** | No interactive elements | N/A | N/A | N/A |

### Findings

| Issue | Location | Severity | Recommendation |
|---|---|---|---|
| RecentTrades rows use `<button>` but have **no visible focus styles** | `RecentTrades/RecentTrades.tsx` | **High** | Add `outline: 2px solid #60A5FA` on `:focus-visible` for all interactive elements. |
| RecentTrades expanded panel cannot be closed with Escape | `RecentTrades/RecentTrades.tsx` | **Medium** | Add `onKeyDown` handler for `Escape` key to close expanded panel. |
| No interactive elements in most widgets | All cards | ✅ **Not a problem** | Dashboard widgets are primarily read-only displays. Interactive elements are in page-level components (TradingCockpit, Settings, etc.). |
| All `<button>` elements lack `aria-expanded` | RecentTrades `JourneyPanel` | **Medium** | Add `aria-expanded={open}` to the expand button for screen reader support. |

---

## 5. Badge Readability

### Badge Audit

| Badge | Text | Background | Contrast | Readability |
|---|---|---|---|---|
| **ConnectionBadge: LIVE** | `#22C55E` | `#22C55E20` (2% opacity) | ✅ Good | ⚠️ Text is 9px |
| **ConnectionBadge: RECONNECT** | `#F59E0B` | `#F59E0B20` | ✅ Good | ⚠️ 9px |
| **ConnectionBadge: OFFLINE** | `#EF4444` | `#EF444420` | ✅ Good | ⚠️ 9px |
| **StatusBadge (CurrentDecision)** | Dynamic color | `#050A14` (`COLOR_PANEL`) | ✅ Good | ⚠️ 9px, `RADIUS_FULL` padding |
| **LatencyBadge** | Dynamic color | Transparent | ✅ Good | ⚠️ 8px (`FONT_SIZE_XS`) |

### Findings

| Issue | Location | Severity | Recommendation |
|---|---|---|---|
| Badge font size is 8-9px | All badge components | **Medium** | Increase to minimum 10px for readability. Enterprise users at 4K will struggle with 8px badges. |
| Badge background opacity 2% (`#COLOR20`) | `ConnectionBadge.tsx`, `WidgetContainer.tsx` | **Low** | Consider 8-10% opacity for better visibility. |
| No dark mode distinction | All badges | **Low** | Theme is already dark. Not an issue. |

---

## 6. Tables

### Table Audit

| Table | Rows | Columns | Sticky Header | Hover State | Selected State | Scroll |
|---|---|---|---|---|---|---|
| **Positions (PortfolioCard)** | ≤ 4 | 4 | ✅ (via grid) | ❌ No hover | ❌ No selection | ✅ Overflow auto |
| **BotLog** | ≤ 500 | 5 | ✅ (TableHeader outside scroll) | ❌ No hover | ❌ No selection | ✅ overflow-y auto |
| **RecentTrades** | ≤ 50 | 10 + expand | ✅ (TableHeader outside scroll) | ❌ No hover | ❌ No selection | ✅ overflow-y auto |
| **OptionChainTable** | ≤ 25 | 9 | ✅ (header outside scroll) | ❌ No hover | ❌ No selection | ✅ overflow-y auto |

### Findings

| Issue | Location | Severity | Recommendation |
|---|---|---|---|
| No hover state on table rows | All tables | **Medium** | Add subtle background change on hover (`COLOR_ROW_HOVER` is already defined) to help users track rows visually. Currently `COLOR_ROW_HOVER` is used as static background on headers, not as a hover effect. |
| Dense data with monospace font at 9-10px | BotLog (500 rows) | **Medium** | At 500 rows, scanning is difficult. Consider row striping or alternating backgrounds for easier visual tracking. |
| No column sorting | All tables except DataGrid | **Low** | Not required for real-time event logs, but OptionChainTable could benefit from sort by strike/OI/volume. |
| BotLog has no visible max-height constraint on rows | BotLog | **Low** | Each row is 28-32px. 500 rows = ~14000px scroll. Acceptable with overflow-y auto. |

---

## 7. Loading/Empty/Error States

### Current Implementation

| Widget | Loading | Empty | Error | Retry |
|---|---|---|---|---|
| **WidgetBody** (shared) | ✅ `DefaultSkeleton` (6-block grid) | ✅ `DefaultEmptyState` ("No data") | ✅ `DefaultErrorState` (⚠ icon + message) | ✅ Retry button |
| **CurrentDecisionCard** | ✅ WidgetBody loading | ✅ EMPTY state shown | ✅ Error state | ❌ No retry |
| **WinningEdgeCard** | ✅ WidgetBody loading | ✅ Empty when all metrics null | ✅ Error state | ✅ Retry |
| **PortfolioCard** | ✅ WidgetBody loading | ✅ "No open positions" | ✅ Error state | ✅ Retry |
| **BrokerConnectionCard** | ✅ WidgetBody loading | ❌ `empty={false}` always | ✅ Error state | ✅ Retry |
| **BotLog** | ❌ `loading={false}` always | ✅ "Waiting for engine events" | ❌ No error state | ❌ No retry |
| **Latency** | ❌ `loading={false}` always | ✅ empty check | ❌ No error state | ❌ No retry |
| **RecentTrades** | ✅ `loading={true}` when rows empty | ✅ "No completed executions" | ❌ No error state | ❌ No retry |

### Findings

| Issue | Location | Severity | Recommendation |
|---|---|---|---|
| BotLog always sets `loading={false}` | `BotLog/BotLog.tsx` | **Medium** | If the WebSocket is disconnected, users see "Waiting for engine events" — but this is indistinguishable from "no events yet." Add connection-based loading state. |
| Latency always sets `loading={false}` | `Latency/Latency.tsx` | **Medium** | Same issue as BotLog. Show skeleton when WS is disconnected. |
| RecentTrades doesn't show error state | `RecentTrades/RecentTrades.tsx` | **Medium** | If HTTP poll fails OR WS disconnects, no error shown. At minimum, show error when both sources fail. |
| BrokerConnectionCard sets `empty={false}` always | `BrokerConnectionCard.tsx` | **Low** | Even if broker data is empty (no funds, no orders), it still shows the metric grid. This is correct behavior for a status card. |
| CurrentDecisionCard has no retry on error | `CurrentDecisionCard.tsx` | **Low** | If HTTP fails, user must wait for next refresh (1s) or WS event to trigger reload. |

---

## 8. Animations

### Current Animation Usage

| Animation | Location | Type | Smoothness | Purpose |
|---|---|---|---|---|
| **Signal pulse** | CurrentDecisionCard SignalBadge | `transform: scale()` + `textShadow` transition | ✅ 600ms ease | Signals state transition |
| **Skeleton shimmer** | WidgetBody DefaultSkeleton, Skeleton.tsx | `linear-gradient` + background position animation | ✅ 1.5s infinite | Loading placeholder |
| **Chevron rotate** | RecentTrades expand | ChevronDown/ChevronRight swap | ❌ **No transition** | Expand indicator |

### Findings

| Issue | Location | Severity | Recommendation |
|---|---|---|---|
| RecentTrades chevron icon swaps without transition | `RecentTrades/RecentTrades.tsx` | **Low** | Add `transition: transform 0.2s ease` and rotate the chevron instead of swapping icons. |
| No loading shimmer on BotLog/Latency during WS disconnect | BotLog, Latency | **Medium** | Show skeleton shimmer when WebSocket is disconnected instead of static "Waiting" text. This communicates "retrying" vs "idle." |
| No stale data visual indicator | All widgets (except ConnectionBadge) | **Low** | If data is stale (> 3s), widgets continue showing old data without visual indication. The `ConnectionStateOverlay` exists but is only used for extreme states. |

---

## 9. Dashboard Consistency

### Widget Infrastructure Consistency

| Element | WidgetContainer | CurrentDecisionCard | WinningEdgeCard | PortfolioCard | BrokerConnectionCard | BotLog | Latency | RecentTrades |
|---|---|---|---|---|---|---|---|---|
| **Uses WidgetContainer** | ✅ (self) | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| **Uses WidgetBody** | N/A | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| **Uses theme colors** | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| **Uses spacing tokens** | ✅ | ❌ uses raw numbers | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| **Uses radius tokens** | ✅ | ❌ raw `8` for card, `999` for badge | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| **Uses font size tokens** | ✅ | ❌ mixed (9, 11, 16 raw) | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| **Uses font family tokens** | ✅ | ✅ `FONT_MONO` for traceId | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |

### Inconsistencies

| Issue | Location | Severity | Recommendation |
|---|---|---|---|
| CurrentDecisionCard uses raw px values for spacing and radius | `components/CurrentDecisionCard.tsx` | **Low** | Replace `4px 6px` → `SPACING_XS`, `8` → `RADIUS_SM`, `999` → `RADIUS_FULL`, `9` → `FONT_SIZE_SM`, `11` → `FONT_SIZE_LG`, `16` → `FONT_SIZE_2XL` |
| CurrentDecisionCard uses inline `createElement` style instead of JSX | `components/CurrentDecisionCard.tsx` | **Low** | While valid, this breaks consistency with all other widgets that use JSX. Consider refactoring to JSX for maintainability. |
| CurrentDecisionCard defines `ConnectionBadge` in `WidgetContainer.tsx` but doesn't use `ConnectionBadge.tsx` from shared | `WidgetContainer.tsx` | **Low** | Import shared `ConnectionBadge` instead of redefining. |
| CurrentDecisionCard sets `connectionState` based on `useMarketStreamConnection` — but WS and HTTP can be out of sync | `CurrentDecisionCard.tsx` | **Low** | Connection state should reflect the card's actual data source (HTTP backend), not the MarketStream WebSocket. |

---

## 10. Enterprise UX

### Information Density

| Aspect | Assessment |
|---|---|
| **Density** | Very high — 6 widgets on a single viewport, each with 4-12 metrics, tables with 50-500 rows |
| **Scanability** | ⚠️ Moderate — all widgets use consistent layout (header → metrics → content), but the density makes rapid scanning difficult |
| **Visual hierarchy** | ✅ Good — widget headers (uppercase, bold, 10px) clearly separate sections |
| **Cognitive load** | ⚠️ High — especially on BotLog (500 rows) and BrokerConnectionCard (12 metrics + 2 panels) |
| **Color coding** | ✅ Good — green/amber/red consistent across all widgets for success/warning/danger |

### Operational Usability

| Aspect | Assessment |
|---|---|
| **Real-time awareness** | ✅ Connection badges on every widget show LIVE/OFFLINE status |
| **Data freshness** | ✅ `LastUpdated` timestamp on widgets that pass `lastUpdated` prop |
| **Error recovery** | ⚠️ Partial — some widgets have retry, some don't (see §7) |
| **Empty states** | ✅ All widgets handle empty state gracefully |
| **Loading states** | ✅ Consistent skeleton pattern across all widgets |

### Findings

| Issue | Location | Severity | Recommendation |
|---|---|---|---|
| BotLog shows 500 rows by default without filtering | `BotLog/BotLog.tsx` | **Medium** | Add a filter/search bar for event type or stage. 500 rows is overwhelming. |
| No way to pause/resume BotLog | `BotLog/BotLog.tsx` | **Low** | Add a pause button to freeze the log for reading during high-volume events. |
| BrokerConnectionCard shows 12 metrics + 2 order panels | `BrokerConnectionCard.tsx` | **Low** | Consider collapsing non-critical metrics behind a "Show more" toggle. Information density is very high for a single card. |
| No tooltips on metric labels | All metric blocks | **Medium** | Add `title` attributes to metric labels for full names (e.g., "MTM" → "Mark to Market"). This is especially important for financial terminology. |
| `RecentTrades` merges two data sources (HTTP + WS) silently | `RecentTrades/RecentTrades.tsx` | **Low** | User has no visibility into which rows come from HTTP vs WS. Consider showing source indicator. |
| No data export functionality | All tables | **Low** | Enterprise trading platforms typically offer CSV export for audit trails. Not urgent for v2. |

---

## WCAG Review Summary

| Criterion | Status | Notes |
|---|---|---|
| **1.4.1 Use of Color** | ✅ Pass | Color is never the sole differentiator — text labels accompany status colors |
| **1.4.3 Contrast (Minimum)** | ⚠️ Partial | `COLOR_DISABLED` (`#64748B`) fails AA against panel backgrounds |
| **1.4.4 Resize text** | ❌ Fail | No `rem`/`em` usage — all sizes are fixed `px`. Users cannot resize text in browser |
| **1.4.10 Reflow** | ✅ Pass | Dashboard reflows to single column at 1100px |
| **2.1.1 Keyboard** | ❌ Fail | RecentTrades rows lack visible focus styles and Escape handling |
| **2.4.7 Focus Visible** | ❌ Fail | No `:focus-visible` styles on any interactive element |
| **4.1.2 Name, Role, Value** | ❌ Fail | RecentTrades `<button>` rows lack `aria-expanded` and `aria-controls` |
| **4.1.3 Status Messages** | ✅ Pass | Loading/error states use text that screen readers can announce |

### WCAG Compliance: **Partial** (estimated 60-70% coverage)

---

## UX Scorecard

| Category | Score (1-10) | Notes |
|---|---|---|
| **Information Density** | 7 | High density justified for trading dashboard |
| **Scanability** | 6 | Consistent layout but 500-row log is hard to scan |
| **Visual Consistency** | 9 | Excellent — all widgets use shared infrastructure |
| **Responsiveness** | 7 | Good down to 1100px, no 4K optimization |
| **Real-time Feedback** | 8 | Connection badges + last updated timestamps |
| **Error Recovery** | 5 | Inconsistent — some widgets lack retry/error state |
| **Empty States** | 8 | Good — all states handled gracefully |
| **Loading States** | 8 | Good — consistent skeleton pattern |
| **Keyboard Accessibility** | 3 | Poor — focus styles missing, no Escape handling |
| **Readability** | 6 | 8-9px fonts too small for some users |
| **Overall** | **6.7/10** | Good foundation, significant gaps in accessibility |

---

## Accessibility Scorecard

| Category | Score (1-10) | Notes |
|---|---|---|
| **Color Contrast** | 8 | One failing value (`COLOR_DISABLED`) |
| **Keyboard Navigation** | 3 | Focus styles missing, Escape handling missing |
| **Screen Reader** | 5 | Missing ARIA attributes on interactive elements |
| **Text Resize** | 2 | All fixed `px` values — no `rem`/`em` |
| **Focus Indicators** | 2 | No `:focus-visible` anywhere |
| **Motion/Animation** | 8 | Minimal animations, no `prefers-reduced-motion` support |
| **Overall** | **4.7/10** | Requires significant accessibility improvements |

---

## High Priority Improvements

| # | Issue | File | Severity | Effort |
|---|---|---|---|---|
| H1 | Add `:focus-visible` styles to all interactive elements | `RecentTrades/RecentTrades.tsx` + any other interactive components | **High** | 15min |
| H2 | Add `aria-expanded` and `aria-controls` to RecentTrades expand buttons | `RecentTrades/RecentTrades.tsx` | **High** | 10min |
| H3 | Add Escape key handler to close expanded RecentTrades panel | `RecentTrades/RecentTrades.tsx` | **High** | 5min |
| H4 | Add error states for BotLog, Latency, RecentTrades when WebSocket disconnects | `BotLog/BotLog.tsx`, `Latency.tsx`, `RecentTrades/RecentTrades.tsx` | **High** | 30min |
| H5 | Fix `COLOR_DISABLED` contrast — lighten to `#94A3B8` or use only for truly disabled elements | `shared/theme/colors.ts` | **High** | 5min |

## Medium Priority Improvements

| # | Issue | File | Severity | Effort |
|---|---|---|---|---|
| M1 | Convert fixed `px` values to CSS custom properties or `rem` for text resizing | All widget files | **Medium** | 2h |
| M2 | Add hover state to table rows (BotLog, RecentTrades, Positions, OptionChain) | All table components | **Medium** | 15min |
| M3 | Increase minimum font size from 8px to 9px (`FONT_SIZE_XS`) | `shared/theme/colors.ts` | **Medium** | 5min |
| M4 | Add BotLog search/filter by stage or event type | `BotLog/BotLog.tsx` | **Medium** | 1h |
| M5 | Add tooltips (`title` attribute) to all metric labels | All metric blocks | **Medium** | 30min |
| M6 | Add 4K breakpoint scaling in CSS | `DashboardV2FirstViewport.module.css` | **Medium** | 15min |

## Optional Enhancements

| # | Issue | File | Severity | Effort |
|---|---|---|---|---|
| O1 | Add BotLog pause/resume button | `BotLog/BotLog.tsx` | **Low** | 20min |
| O2 | Add chevron rotation animation (CSS transform) instead of icon swap | `RecentTrades/RecentTrades.tsx` | **Low** | 10min |
| O3 | Use JSX in CurrentDecisionCard instead of `createElement` | `components/CurrentDecisionCard.tsx` | **Low** | 1h |
| O4 | Replace raw pixel values with theme tokens in CurrentDecisionCard | `components/CurrentDecisionCard.tsx` | **Low** | 15min |
| O5 | Add `@media (prefers-reduced-motion)` to disable animations | `shared/components/widget/WidgetBody.tsx`, `CurrentDecisionCard.tsx` | **Low** | 10min |
| O6 | BrokerConnectionCard collapsible metric sections | `components/BrokerConnectionCard.tsx` | **Low** | 30min |

---

## UX Findings Detail

### F1 — BotLog Information Overload

**File:** `frontend/src/dashboard_v2/BotLog/BotLog.tsx`  
**Issue:** 500-row log with no filtering, search, or categorization. Each WS event adds a row.  
**Severity:** Medium  
**Recommendation:** Add:
- Tab-based filtering (All | Scanner | Orders | Risk | Positions)
- Search input field
- "Pause" button to freeze log during high-volume events  
**Effort:** 1-2 hours

### F2 — Missing Hover on Table Rows

**Files:** All table-rendering components  
**Issue:** No visual hover state. `COLOR_ROW_HOVER` (`#0B1220`) is used as static background on headers, not interactively.  
**Severity:** Medium  
**Recommendation:** Add `:hover { background: COLOR_ROW_HOVER }` on all table row elements.  
**Effort:** 15 minutes

### F3 — Fixed Pixel Typography

**Files:** All components using FONT_SIZE_* tokens  
**Issue:** All font sizes are defined in `px` values. Users cannot resize text via browser settings (Ctrl+Scroll).  
**Severity:** Medium  
**Recommendation:** Define root font size on `<html>` and use `rem` units throughout. Or provide a CSS custom property approach that respects user preferences.  
**Effort:** 2-3 hours (pervasive change)

### F4 — Data Source Ambiguity in RecentTrades

**File:** `frontend/src/dashboard_v2/RecentTrades/RecentTrades.tsx`  
**Issue:** Merges HTTP portfolio data + WS trading data without indicating the source. Users can't distinguish "real" broker trades from scanner candidates.  
**Severity:** Low  
**Recommendation:** Add a small source badge ("PORTFOLIO" vs "LIVE") or treat WS trades as primary and only include portfolio data as supplementary.  
**Effort:** 20 minutes

### F5 — WidgetContainer Duplicate Components

**File:** `frontend/src/shared/components/widget/WidgetContainer.tsx`  
**Issue:** Defines its own `ConnectionBadge` and `LatencyBadge` components inline, duplicating the shared versions in `ConnectionBadge.tsx` and `LatencyBadge.tsx`.  
**Severity:** Low  
**Recommendation:** Import and use the shared components. Ensures consistent future changes.  
**Effort:** 10 minutes

---

## Responsive Design Audit

| Viewport | Top Cards | Bottom Row | Text Readability | Scroll |
|---|---|---|---|---|
| **1920px** (primary target) | ✅ 3-col grid | ✅ 3-col grid | ✅ Good | ❌ No scroll needed |
| **2560px** (QHD) | ✅ 3-col, wide | ✅ 3-col, wide | ⚠️ Text relatively small | ❌ No scroll |
| **3840px** (4K UHD) | ✅ Stretched 3-col | ✅ Stretched 3-col | ❌ **8px text is too small** | ❌ No scroll |
| **1366px** (laptop) | ✅ 3-col grid | ✅ 3-col, narrow latency | ✅ Good | ❌ No scroll |
| **1100px** (small laptop) | ✅ 1-col stack | ✅ 1-col stack | ✅ Good | ✅ Vertical scroll |
| **768px** (tablet) | ✅ 1-col stack | ✅ 1-col stack | ⚠️ Metric text may wrap | ✅ Vertical scroll |

---

## Implementation Order (Agreed)

Based on review feedback, the following implementation order prioritizes **usability and correctness first**, keeping performance optimizations evidence-driven.

### Phase 1 — Accessibility Fixes (P0)

| Step | Issue | File | Effort |
|---|---|---|---|
| 1 | Add `:focus-visible` styles to all interactive elements | `RecentTrades/RecentTrades.tsx` | 15min |
| 2 | Add `aria-expanded` to RecentTrades expand buttons | `RecentTrades/RecentTrades.tsx` | 10min |
| 3 | Add Escape key handler to close expanded panel | `RecentTrades/RecentTrades.tsx` | 5min |
| 4 | Fix `COLOR_DISABLED` contrast — lighten to `#94A3B8` or restrict usage | `shared/theme/colors.ts` | 5min |

### Phase 2 — UX Fixes (P1)

| Step | Issue | File | Effort |
|---|---|---|---|
| 5 | Add loading/error states for WS-dependent widgets (BotLog, Latency, RecentTrades) | `BotLog/BotLog.tsx`, `Latency.tsx`, `RecentTrades/RecentTrades.tsx` | 30min |
| 6 | Add subtle hover states for table rows | All table components | 15min |
| 7 | Add tooltips (`title` attribute) to abbreviated metric labels (MTM, OI, etc.) | All metric components | 30min |

### Phase 3 — Performance (only after measurement) — P2

| Step | Issue | File | Effort |
|---|---|---|---|
| 8 | **Verify** WebSocket connection count via Chrome DevTools Network → WS tab | N/A | 5min |
| 9 | **Profile** renders with React DevTools — BotLog, RecentTrades, BrokerConnectionCard | N/A | 30min |
| 10 | Memoize BotLog `LogRow` (only if profiler shows expensive commits) | `BotLog/BotLog.tsx` | 30min |
| 11 | Memoize RecentTrades `LogRow` (only if profiler shows expensive commits) | `RecentTrades/RecentTrades.tsx` | 30min |
| 12 | Memoize BrokerConnectionCard `MetricBlock` + `OrderPanel` | `components/BrokerConnectionCard.tsx` | 30min |
| 13 | Memoize static `TableHeader` components | `BotLog/BotLog.tsx`, `RecentTrades/RecentTrades.tsx` | 15min |
| 14 | Mount `TradingCockpitProvider` **(only if step 8 confirms duplicate WS connections)** | `DashboardV2.tsx` or `DashboardProvider.tsx` | 1h |

### Phase 4 — Visual Polish (P3)

| Step | Issue | File | Effort |
|---|---|---|---|
| 15 | Increase `FONT_SIZE_XS` from 8px to 9-10px (if readability testing confirms) | `shared/theme/colors.ts` | 5min |
| 16 | Add 4K breakpoint in CSS (`@media min-width: 2560px`) | `DashboardV2FirstViewport.module.css` | 15min |
| 17 | Remove duplicate inline `ConnectionBadge`/`LatencyBadge` from WidgetContainer | `WidgetContainer.tsx` | 10min |

### ❌ Skipped for now

| Recommendation | Reason |
|---|---|
| px → rem conversion | Large cross-cutting refactor. Internal dashboard with controlled environments — increasing minimum font sizes achieves same benefit. |
| CurrentDecisionCard `createElement` → JSX | Cosmetic. Not worth the risk of introducing bugs. |
| BotLog pause/resume | Product enhancement, not architectural or accessibility fix. |
| Data export | Product enhancement, not architectural or accessibility fix. |
| Lazy `deriveScannerStages` | Adds complexity without confirmed benefit. |
| Context splitting for MarketStream | Not needed — DashboardV2 is a light consumer. |

---

*End of Phase 12 Report*

