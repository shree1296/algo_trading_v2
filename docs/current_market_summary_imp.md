# Current Market Summary — Complete Implementation Reference

## Overview

The **Current Market Summary** widget is displayed at the top of the **Trading Cockpit** page. It shows real-time market intelligence using data from the `MarketStreamProvider`:

| Metric | Source |
|--------|--------|
| Market Regime | `niftyAnalytics.regime` (e.g. `NORMAL_EXPIRY`) |
| PCR | `niftyAnalytics.pcr` (e.g. `0.91`) |
| Max Pain | `niftyAnalytics.maxPain` (e.g. `24200`) |
| Money Flow | Derived from `niftyAnalytics.sentiment` |
| Market Breadth | Derived from `niftyAnalytics.sentiment` |
| AI Market Bias | `niftyAnalytics.sentiment` (e.g. `Neutral`) |
| Confidence | Derived: `Math.min(Math.round(pcr * 85), 99)` |

---

## File 1: `frontend/src/trading_cockpit/TradingCockpit.tsx`

The page layout that renders `<MarketSummary>` as the first section.

```tsx
import React, { lazy, Suspense } from 'react';
import MarketSummary from "./components/MarketSummary/MarketSummary";
import CurrentDecisionCard from "./components/CurrentDecision/CurrentDecisionCard";
import WinningEdgePanel from "./components/WinningEdge/WinningEdgePanel";
import LiveScannerLeaderboard from "./components/Scanner/LiveScannerLeaderboard";
import PortfolioSummary from "./components/Portfolio/PortfolioSummary";
import ExecutionStatus from "./components/ExecutionStatus/ExecutionStatus";

const AIReasoning = lazy(() => import("./components/AI/AIReasoning"));
const SystemHealthRibbon = lazy(() => import("./components/Health/SystemHealthRibbon"));

import styles from "./TradingCockpit.module.css";

function LazyFallback() {
  return React.createElement('div', {
    style: {
      height: '100%', display: 'flex', alignItems: 'center', justifyContent: 'center',
      background: '#11151C', border: '1px solid #262F3D', borderRadius: 16,
      color: '#64748B', fontSize: 10, fontWeight: 700,
      textTransform: 'uppercase', letterSpacing: '0.08em'
    }
  }, 'Loading...');
}

export default function TradingCockpit() {
  return React.createElement(
    'div',
    {
      className: styles.viewportGrid,
      style: { flex: 1, minHeight: 0 },
    },
    React.createElement('div', { className: styles.main },
      React.createElement('div', { className: styles.mainInner },

        // ── Current Market Summary ──
        React.createElement('section', { className: styles.marketSummarySection, key: 'market' },
          React.createElement(MarketSummary, null)
        ),

        React.createElement('div', { className: styles.heroGrid, key: 'hero' },
          React.createElement('div', { className: styles.heroCard, key: 'cd' }, React.createElement(CurrentDecisionCard, null)),
          React.createElement('div', { className: styles.heroCard, key: 'we' }, React.createElement(WinningEdgePanel, null)),
          React.createElement('div', { className: styles.heroCard, key: 'll' }, React.createElement(LiveScannerLeaderboard, null))
        ),

        React.createElement('div', { className: styles.portfolioRow, key: 'portfolio' },
          React.createElement('div', { className: styles.portfolioCard, key: 'ps' }, React.createElement(PortfolioSummary, null)),
          React.createElement('div', { className: styles.portfolioCard, key: 'es' }, React.createElement(ExecutionStatus, null))
        ),

        React.createElement('div', { className: styles.aiRow, key: 'ai' },
          React.createElement(Suspense, { fallback: React.createElement(LazyFallback, null) },
            React.createElement(AIReasoning, null)
          )
        )
      )
    ),

    React.createElement('div', { className: styles.healthRibbon, key: 'health' },
      React.createElement(Suspense, { fallback: null },
        React.createElement(SystemHealthRibbon, null)
      )
    )
  );
}
```

---

## File 2: `TradingCockpit.module.css`

CSS layout for the Trading Cockpit page, including the market summary section.

```css
/* Trading Cockpit Production Layout - matches docs/trading-cockpit-homepage.md */
/* Dark theme (#050A14) matching Dashboard V2 */

.viewportGrid {
    flex: 1;
    min-height: 0;
    width: 100%;
    display: flex;
    flex-direction: column;
    overflow: hidden;
}

.main {
    flex: 1;
    min-height: 0;
    overflow-y: auto;
    overflow-x: hidden;
    display: flex;
    flex-direction: column;
    scrollbar-width: none;
    -ms-overflow-style: none;
}
.main::-webkit-scrollbar {
    display: none;
}

.mainInner {
    display: flex;
    flex-direction: column;
    gap: 10px;
    padding: 10px;
}

.marketSummarySection {
    flex-shrink: 0;
    width: 100%;
}

.heroGrid {
    display: grid;
    grid-template-columns: 1fr 1fr 1.5fr;
    gap: 10px;
    min-height: 280px;
    max-height: 340px;
    flex-shrink: 0;
}

.heroCard {
    height: 100%;
    min-height: 0;
    border-radius: 16px;
    overflow: hidden;
    display: flex;
    flex-direction: column;
}

.heroCard > * {
    width: 100%;
    height: 100%;
    flex: 1;
    min-height: 0;
}

.portfolioRow {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 10px;
    min-height: 200px;
    max-height: 260px;
    flex-shrink: 0;
}

.portfolioCard {
    height: 100%;
    min-height: 0;
    border-radius: 16px;
    overflow: hidden;
    display: flex;
    flex-direction: column;
}

.portfolioCard > * {
    width: 100%;
    height: 100%;
    flex: 1;
    min-height: 0;
}

.aiRow {
    flex: 1;
    min-height: 200px;
    overflow: hidden;
    border-radius: 16px;
}

.aiRow > * {
    width: 100%;
    height: 100%;
}

.healthRibbon {
    flex-shrink: 0;
    height: 32px;
    width: 100%;
}

@media (max-width: 1366px) {
    .heroGrid {
        grid-template-columns: 1fr 1fr 1.3fr;
        min-height: 240px;
        max-height: 300px;
    }
    .portfolioRow {
        min-height: 180px;
        max-height: 220px;
    }
}

@media (max-width: 1100px) {
    .mainInner {
        overflow: hidden;
        gap: 8px;
    }
    .heroGrid {
        grid-template-columns: 1fr;
        min-height: auto;
        max-height: none;
    }
    .portfolioRow {
        grid-template-columns: 1fr;
        min-height: auto;
        max-height: none;
    }
    .aiRow {
        min-height: 150px;
    }
}
```

---

## File 3: `frontend/src/trading_cockpit/components/MarketSummary/MarketSummary.tsx`

**This is the core component** — renders the 7-column metric grid.

```tsx
import React from 'react';
import { useMarketStreamAnalytics, useMarketStreamConnection } from '../../../shared/hooks/useMarketStream';
import {
  WidgetContainer,
  WidgetBody,
} from '../../../shared/components/widget';
import {
  COLOR_SUCCESS,
  COLOR_DANGER,
  COLOR_WARNING,
  COLOR_MUTED,
  COLOR_TEXT,
  COLOR_TEXT_PRIMARY,
  COLOR_PANEL,
  COLOR_BORDER,
  FONT_MONO,
  FONT_SIZE_XS,
  FONT_SIZE_SM,
  FONT_SIZE_MD,
  SPACING_SM,
  SPACING_XS,
  SPACING_XXS,
  SPACING_XL,
  SPACING_LG,
} from '../../../shared/theme/colors';
import { TrendingUp, TrendingDown, Minus, BarChart3, Shield, Zap, Activity } from 'lucide-react';

function getSentimentColor(sent: string | null): string {
  const s = (sent || '').toLowerCase();
  if (s.includes('bullish')) return COLOR_SUCCESS;
  if (s.includes('bearish')) return COLOR_DANGER;
  return COLOR_MUTED;
}

function getRegimeColor(regime: string | null): string {
  const r = (regime || '').toLowerCase();
  if (r.includes('bullish') || r.includes('trending')) return COLOR_SUCCESS;
  if (r.includes('bearish') || r.includes('distribution')) return COLOR_DANGER;
  return COLOR_WARNING;
}

function getSentimentIcon(sent: string | null): React.ReactElement {
  const s = (sent || '').toLowerCase();
  if (s.includes('bullish')) return <TrendingUp size={12} className="text-emerald-400" />;
  if (s.includes('bearish')) return <TrendingDown size={12} className="text-rose-400" />;
  return <Minus size={12} className="text-slate-400" />;
}

function Metric(props: { icon: React.ReactNode; label: string; value: string; valueColor?: string }): React.ReactElement {
  return React.createElement('div', {
    style: {
      background: COLOR_PANEL,
      border: `1px solid ${COLOR_BORDER}`,
      borderRadius: 10,
      padding: `${SPACING_XS}px ${SPACING_XS}px`,
    },
  },
    React.createElement('div', { style: { display: 'flex', alignItems: 'center', gap: 4, marginBottom: SPACING_XS } },
      React.createElement('span', { style: { display: 'flex' } }, props.icon),
      React.createElement('span', {
        style: {
          color: COLOR_MUTED,
          fontSize: FONT_SIZE_XS,
          fontWeight: 900,
          textTransform: 'uppercase',
          letterSpacing: '0.06em',
        },
      }, props.label)
    ),
React.createElement('div', {
        style: {
          color: props.valueColor || COLOR_TEXT_PRIMARY,
          fontSize: FONT_SIZE_SM,
          fontWeight: 900,
          fontFamily: FONT_MONO,
        },
      }, props.value)
  );
}

const MarketSummary: React.FC = () => {
  const niftyAnalytics = useMarketStreamAnalytics('NIFTY');
  const { connectionState } = useMarketStreamConnection();
  const isDisconnected = connectionState === 'disconnected' || connectionState === 'unavailable';

  const regime = niftyAnalytics?.regime || null;
  const pcr = niftyAnalytics?.pcr ?? null;
  const maxPain = niftyAnalytics?.maxPain ?? null;
  const sentiment = niftyAnalytics?.sentiment || null;

  const marketRegime = regime || '--';
  const moneyFlow = sentiment && sentiment.toLowerCase().includes('bullish') ? 'Positive' : sentiment && sentiment.toLowerCase().includes('bearish') ? 'Negative' : 'Neutral';
  const breadth = sentiment && sentiment.toLowerCase().includes('bullish') ? 'Strong' : sentiment && sentiment.toLowerCase().includes('bearish') ? 'Weak' : 'Balanced';
  const aiBias = sentiment || '--';
  const confidence = pcr != null ? (pcr > 1.0 ? 'High' : pcr > 0.7 ? 'Moderate' : 'Low') : '--';
  const confidencePct = pcr != null ? Math.min(Math.round(pcr * 85), 99) : null;

  return (
    <WidgetContainer
      title="Current Market Summary"
      connectionState={isDisconnected ? 'disconnected' : 'connected'}
      style={{ padding: SPACING_XS }}
    >
      <WidgetBody
        loading={false}
        empty={false}
        error={isDisconnected ? 'Waiting for Market Feed…' : undefined}
      >
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(7, 1fr)', gap: SPACING_XS }}>
          <Metric
            icon={<Zap size={12} color={COLOR_WARNING} />}
            label="Market Regime"
            value={marketRegime}
            valueColor={getRegimeColor(regime)}
          />
          <Metric
            icon={<Activity size={12} color="#A855F7" />}
            label="PCR"
            value={pcr !== null ? pcr.toFixed(2) : '--'}
          />
          <Metric
            icon={<Shield size={12} color="#3B82F6" />}
            label="Max Pain"
            value={maxPain !== null ? maxPain.toLocaleString() : '--'}
          />
          <Metric
            icon={<TrendingUp size={12} color={COLOR_SUCCESS} />}
            label="Money Flow"
            value={moneyFlow}
            valueColor={moneyFlow === 'Positive' ? COLOR_SUCCESS : moneyFlow === 'Negative' ? COLOR_DANGER : COLOR_MUTED}
          />
          <Metric
            icon={<BarChart3 size={12} color={COLOR_SUCCESS} />}
            label="Market Breadth"
            value={breadth}
            valueColor={breadth === 'Strong' ? COLOR_SUCCESS : breadth === 'Weak' ? COLOR_DANGER : COLOR_MUTED}
          />
          <Metric
            icon={getSentimentIcon(sentiment)}
            label="AI Market Bias"
            value={aiBias}
            valueColor={aiBias !== '--' ? getSentimentColor(sentiment) : COLOR_MUTED}
          />
          <Metric
            icon={<Zap size={12} color="#A855F7" />}
            label="Confidence"
            value={confidencePct !== null ? confidencePct + '%' : confidence}
            valueColor={confidence === 'High' ? COLOR_SUCCESS : confidence === 'Moderate' ? COLOR_WARNING : COLOR_MUTED}
          />
        </div>
      </WidgetBody>
    </WidgetContainer>
  );
};

export default React.memo(MarketSummary);
```

### Data Derivation Logic

The component derives display values from `MarketAnalytics`:

```ts
// Raw data from useMarketStreamAnalytics('NIFTY')
interface MarketAnalytics {
  instrumentId: string;                          // "NIFTY"
  pcr: number | null;                            // e.g. 0.91
  maxPain: number | null;                        // e.g. 24200
  atm: number;                                   // ATM strike
  spot: number;                                  // Current spot
  sentiment: string;                             // e.g. "Neutral", "Bullish"
  regime: string;                                // e.g. "NORMAL_EXPIRY", "TRENDING"
  chainQuality?: Record<string, unknown>;
  expiry: string | null;                         // Nearest expiry date
  timestamp: number;                             // Epoch seconds
  source: string;                                // "ws" or "poll"
}

// Derived Computations
const marketRegime = regime || '--';

// Money Flow: derived from sentiment
const moneyFlow = sentiment?.toLowerCase().includes('bullish') ? 'Positive'
                : sentiment?.toLowerCase().includes('bearish')  ? 'Negative'
                : 'Neutral';

// Market Breadth: derived from sentiment
const breadth = sentiment?.toLowerCase().includes('bullish') ? 'Strong'
              : sentiment?.toLowerCase().includes('bearish')  ? 'Weak'
              : 'Balanced';

// AI Bias: direct sentiment
const aiBias = sentiment || '--';

// Confidence: derived from PCR
const confidence = pcr > 1.0 ? 'High' : pcr > 0.7 ? 'Moderate' : 'Low';
const confidencePct = Math.min(Math.round(pcr * 85), 99);  // e.g. 0.91 * 85 = 77%
```

---

## File 4: `frontend/src/shared/components/widget/WidgetContainer.tsx`

Shared widget wrapper providing consistent title, subtitle, connection badge, latency, and timestamp for all widgets.

```tsx
import React, { type ReactNode } from "react";
import type { ConnectionState } from "../../types/widget-state";
import {
  COLOR_SUCCESS, COLOR_DANGER, COLOR_WARNING, COLOR_MUTED,
  COLOR_TEXT_WHITE, COLOR_CARD_BG, COLOR_CARD_BORDER,
  COLOR_BADGE_GREEN_BG, COLOR_BADGE_GREEN_BORDER,
  COLOR_BADGE_RED_BG, COLOR_BADGE_RED_BORDER,
  COLOR_BADGE_YELLOW_BG, COLOR_BADGE_YELLOW_BORDER,
  RADIUS_XL, RADIUS_FULL,
  SPACING_2XL, SPACING_MD, SPACING_XS, SPACING_XXS, SPACING_SM,
  FONT_SIZE_XS, FONT_SIZE_SM, FONT_SIZE_MD, FONT_MONO,
} from "../../theme/colors";

export interface WidgetContainerProps {
  title: string;
  subtitle?: string;
  latency?: number | null;
  lastUpdated?: number | null;
  connectionState?: ConnectionState;
  showConnectionBadge?: boolean;
  action?: ReactNode;
  children: ReactNode;
  style?: React.CSSProperties;
}

function ConnectionBadge(props: { state: ConnectionState }): React.ReactElement {
  const labels: Record<string, { label: string; color: string; bg: string; border: string }> = {
    connected: { label: "LIVE", color: COLOR_SUCCESS, bg: COLOR_BADGE_GREEN_BG, border: `1px solid ${COLOR_BADGE_GREEN_BORDER}` },
    reconnecting: { label: "RECONNECT", color: COLOR_WARNING, bg: COLOR_BADGE_YELLOW_BG, border: `1px solid ${COLOR_BADGE_YELLOW_BORDER}` },
    disconnected: { label: "OFFLINE", color: COLOR_DANGER, bg: COLOR_BADGE_RED_BG, border: `1px solid ${COLOR_BADGE_RED_BORDER}` },
    unavailable: { label: "OFFLINE", color: COLOR_DANGER, bg: COLOR_BADGE_RED_BG, border: `1px solid ${COLOR_BADGE_RED_BORDER}` },
  };
  const cfg = labels[props.state] || labels.connected;
  return React.createElement('span', {
    style: {
      background: cfg.bg, color: cfg.color, border: cfg.border,
      borderRadius: RADIUS_FULL, padding: `${SPACING_XXS}px ${SPACING_MD}px`,
      fontSize: FONT_SIZE_SM, fontWeight: 900, textTransform: 'uppercase',
      letterSpacing: '0.12em', lineHeight: 1.4, whiteSpace: 'nowrap',
    },
  }, cfg.label);
}

function LatencyBadge(props: { latency: number }): React.ReactElement {
  const color = props.latency < 30 ? COLOR_SUCCESS : props.latency < 100 ? COLOR_WARNING : COLOR_DANGER;
  const borderColor = props.latency < 30 ? COLOR_BADGE_GREEN_BORDER : props.latency < 100 ? COLOR_BADGE_YELLOW_BORDER : COLOR_BADGE_RED_BORDER;
  return React.createElement('span', {
    style: {
      color, border: `1px solid ${borderColor}`, borderRadius: RADIUS_FULL,
      padding: `${SPACING_XXS}px ${SPACING_SM}px`, fontSize: FONT_SIZE_XS,
      fontWeight: 900, fontFamily: FONT_MONO, whiteSpace: 'nowrap',
    },
  }, props.latency + 'ms');
}

function LastUpdated(props: { timestamp: number }): React.ReactElement {
  return React.createElement('span', {
    style: { color: COLOR_MUTED, fontSize: FONT_SIZE_XS, fontFamily: FONT_MONO, whiteSpace: 'nowrap' },
  }, new Date(props.timestamp).toLocaleTimeString());
}

const WidgetContainer: React.FC<WidgetContainerProps> = ({
  title, subtitle, latency, lastUpdated, connectionState = "connected",
  showConnectionBadge = true, action, children, style,
}) => {
  return React.createElement('section', {
    style: {
      background: COLOR_CARD_BG, border: `1px solid ${COLOR_CARD_BORDER}`,
      borderRadius: RADIUS_XL, padding: SPACING_2XL,
      height: '100%', display: 'flex', flexDirection: 'column',
      overflow: 'hidden', ...style,
    },
  },
    React.createElement('header', {
      style: {
        display: 'flex', justifyContent: 'space-between', alignItems: 'center',
        marginBottom: SPACING_MD, flexShrink: 0, gap: SPACING_MD,
      },
    },
      React.createElement('div', {
        style: {
          display: 'flex', flexDirection: 'column', gap: SPACING_XS, minWidth: 0,
        },
      },
        React.createElement('div', {
          style: {
            color: COLOR_TEXT_WHITE, fontSize: FONT_SIZE_MD, fontWeight: 900,
            textTransform: 'uppercase', letterSpacing: '1px',
            whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis',
          },
        }, title),
        subtitle
          ? React.createElement('div', {
            style: {
              color: COLOR_MUTED, fontSize: FONT_SIZE_XS, fontWeight: 700,
              textTransform: 'uppercase', letterSpacing: '0.06em',
              whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis',
            },
          }, subtitle)
          : null,
      ),
      React.createElement('div', {
        style: {
          display: 'flex', alignItems: 'center', gap: SPACING_MD, flexShrink: 0,
        },
      },
        lastUpdated != null ? React.createElement(LastUpdated, { timestamp: lastUpdated }) : null,
        latency != null ? React.createElement(LatencyBadge, { latency }) : null,
        showConnectionBadge ? React.createElement(ConnectionBadge, { state: connectionState }) : null,
        action,
      ),
    ),
    children,
  );
};

export default React.memo(WidgetContainer);
```

---

## File 5: `frontend/src/shared/components/widget/WidgetBody.tsx`

Handles loading / empty / error / content states for all widgets.

```tsx
import React, { type ReactNode } from "react";
import {
  COLOR_DANGER, COLOR_MUTED, COLOR_PANEL, COLOR_BORDER,
  COLOR_BADGE_RED_BG, COLOR_BADGE_RED_BORDER,
  COLOR_SKELETON_DARK, COLOR_SKELETON_LIGHT,
  RADIUS_MD, RADIUS_FULL, FONT_SIZE_LG, FONT_SIZE_SM, FONT_SIZE_MD,
  SPACING_MD, SPACING_3XL,
} from "../../theme/colors";

export interface WidgetBodyProps {
  loading: boolean;
  empty?: boolean;
  error?: string | null;
  skeleton?: ReactNode;
  emptyState?: ReactNode;
  errorFallback?: ReactNode;
  onRetry?: () => void;
  retryLabel?: string;
  children: ReactNode;
}

/** Default skeleton with 6 metric blocks in a 2-column grid. */
export const DefaultSkeleton: React.FC = () => (
  <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 6, flex: 1, alignContent: "start" }}>
    {Array.from({ length: 6 }).map((_, i) => {
      const skeletonGradient = `linear-gradient(90deg, ${COLOR_SKELETON_DARK} 25%, ${COLOR_SKELETON_LIGHT} 50%, ${COLOR_SKELETON_DARK} 75%)`;
      return (
        <div key={i} style={{ border: `1px solid ${COLOR_BORDER}`, borderRadius: RADIUS_MD, background: COLOR_PANEL, padding: "6px 8px" }}>
          <div style={{ width: "60%", height: 8, borderRadius: 4, background: skeletonGradient, backgroundSize: "200% 100%", animation: "skeleton-shimmer 1.5s ease-in-out infinite", marginBottom: 6 }} />
          <div style={{ width: "80%", height: 14, borderRadius: 4, background: skeletonGradient, backgroundSize: "200% 100%", animation: "skeleton-shimmer 1.5s ease-in-out infinite" }} />
        </div>
      );
    })}
  </div>
);

/** Default empty state. */
export const DefaultEmptyState: React.FC<{ message?: string }> = ({ message = "No data" }) => (
  <div style={{ flex: 1, display: "flex", alignItems: "center", justifyContent: "center", color: COLOR_MUTED, fontSize: FONT_SIZE_LG, fontWeight: 700, textTransform: "uppercase", letterSpacing: "0.08em" }}>
    {message}
  </div>
);

/** Default error state. */
export const DefaultErrorState: React.FC<{ message?: string; onRetry?: () => void; retryLabel?: string }> = ({
  message = "Backend Error", onRetry, retryLabel = "Retry",
}) => (
  <div style={{ flex: 1, display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "center", gap: SPACING_MD, padding: SPACING_3XL }}>
    <div style={{ color: COLOR_DANGER, fontSize: 14 }}>⚠</div>
    <div style={{ color: COLOR_DANGER, fontSize: FONT_SIZE_SM, fontWeight: 900, textTransform: "uppercase", letterSpacing: "0.08em" }}>
      {message}
    </div>
    {onRetry && (
      <button onClick={onRetry} style={{ background: COLOR_BADGE_RED_BG, color: COLOR_DANGER, border: `1px solid ${COLOR_BADGE_RED_BORDER}`, borderRadius: RADIUS_FULL, padding: "6px 16px", fontSize: FONT_SIZE_SM, fontWeight: 900, textTransform: "uppercase", letterSpacing: "0.1em", cursor: "pointer" }}>
        {retryLabel}
      </button>
    )}
  </div>
);

const WidgetBody: React.FC<WidgetBodyProps> = ({
  loading, empty = false, error, skeleton, emptyState, errorFallback, onRetry, retryLabel, children,
}) => {
  if (loading) return <>{skeleton || <DefaultSkeleton />}</>;
  if (error) return <>{errorFallback || <DefaultErrorState message={error} onRetry={onRetry} retryLabel={retryLabel} />}</>;
  if (empty) return <>{emptyState || <DefaultEmptyState />}</>;
  return <>{children}</>;
};

export default React.memo(WidgetBody);
```

---

## File 6: `frontend/src/shared/hooks/useMarketStream.ts`

React hooks consuming provider context for market data access.

```tsx
/**
 * ===============================================================
 * useMarketStream — Consume market data from MarketStreamProvider
 * Layer 0 — Shared Infrastructure
 * ===============================================================
 *
 * Primary hook for all widgets to access market data.
 * Never call API/WebSocket directly — always use this hook.
 *
 * Usage:
 *   const { ticks, analytics, health } = useMarketStream();
 *   const niftyTick = useMarketStreamTick("NIFTY");
 *   const niftyAnalytics = useMarketStreamAnalytics("NIFTY");
 *
 * ===============================================================
 */

import { useContext, useMemo } from "react";
import { MarketStreamContext, type MarketStreamContextValue } from "../providers/MarketStreamProvider";
import type { MarketTick, MarketAnalytics, OptionChainSnapshot } from "../types/feed";

/** Full market stream context — use sparingly (for dashboard-level components). */
export function useMarketStream(): MarketStreamContextValue {
  const ctx = useContext(MarketStreamContext);
  if (!ctx) {
    throw new Error("useMarketStream must be used within a <MarketStreamProvider>");
  }
  return ctx;
}

/** Latest tick for a specific instrument. */
export function useMarketStreamTick(instrumentId: string): MarketTick | null {
  const { ticks } = useMarketStream();
  return useMemo(() => ticks[instrumentId] ?? null, [ticks, instrumentId]);
}

/** Latest analytics for a specific instrument. */
export function useMarketStreamAnalytics(instrumentId: string): MarketAnalytics | null {
  const { analytics } = useMarketStream();
  return useMemo(() => analytics[instrumentId] ?? null, [analytics, instrumentId]);
}

/** Latest option chain for a specific instrument. */
export function useMarketStreamOptionChain(instrumentId: string): OptionChainSnapshot | null {
  const { optionChains } = useMarketStream();
  return useMemo(() => optionChains[instrumentId] ?? null, [optionChains, instrumentId]);
}

/** Connection state of the market stream. */
export function useMarketStreamConnection() {
  const { health } = useMarketStream();
  return useMemo(
    () => ({
      connectionState: health.connectionState,
      isConnected: health.connectionState === "connected",
      latencyMs: health.latencyMs,
      ticksReceived: health.ticksReceived,
      lastTickAt: health.lastTickAt,
      lastHeartbeatAt: health.lastHeartbeatAt,
    }),
    [health],
  );
}

/** Data age for a specific instrument (ms since last tick). */
export function useMarketStreamAge(instrumentId: string): number {
  const { lastTickAt, age } = useMarketStream();
  const lastTick = lastTickAt[instrumentId];
  if (lastTick == null) return 0;
  return useMemo(() => age, [age]);
}
```

---

## File 7: `frontend/src/shared/types/feed.ts`

Type definitions for market feed data (MarketTick, MarketAnalytics, OptionChainSnapshot, etc.).

```ts
/**
 * ===============================================================
 * Market Feed Types
 * Layer 0 — Shared Infrastructure
 * ===============================================================
 *
 * Standard types for market data ticks, streaming snapshots,
 * and analytics updates. These types are consumed by the
 * MarketStreamProvider and all downstream widgets.
 *
 * ===============================================================
 */

import type { ConnectionState } from "./widget-state";

/** A single market tick (spot price, volume, OI). */
export interface MarketTick {
  instrumentId: string;
  ltp: number;
  change?: number;
  changePercent?: number;
  high?: number;
  low?: number;
  volume: number;
  oi: number;
  open?: number;
  prevClose?: number;
  timestamp: number;
  feedTimestamp?: number;
  sequence?: number;
  source: string;
}

/** Market analytics snapshot (PCR, max pain, sentiment, regime). */
export interface MarketAnalytics {
  instrumentId: string;
  pcr: number | null;
  maxPain: number | null;
  atm: number;
  spot: number;
  sentiment: string;
  regime: string;
  chainQuality?: Record<string, unknown>;
  expiry: string | null;
  timestamp: number;
  source: string;
}

/** An option chain entry (single strike row). */
export interface OptionChainEntry {
  strike: number;
  expiry: string;
  ce_ltp: number;
  ce_oi: number;
  ce_volume: number;
  ce_iv?: number;
  pe_ltp: number;
  pe_oi: number;
  pe_volume: number;
  pe_iv?: number;
  [key: string]: unknown;
}

/** Full option chain for an instrument. */
export interface OptionChainSnapshot {
  instrumentId: string;
  atm: number;
  spot: number;
  pcr: number | null;
  maxPain: number | null;
  expiry: string | null;
  chain: OptionChainEntry[];
  timestamp: number;
  source: string;
}

/** Envelope for all feed messages. */
export interface FeedMessage {
  type: "tick" | "snapshot" | "analytics" | "option_chain" | "heartbeat";
  instrumentId?: string;
  symbol?: string;
  data: unknown;
  server_ts?: number;
  sequence?: number;
}

/** Summary of overall market stream connection health. */
export interface MarketStreamHealth {
  connectionState: ConnectionState;
  connectedAt: number | null;
  lastTickAt: number | null;
  lastHeartbeatAt: number | null;
  ticksReceived: number;
  reconnectAttempts: number;
  latencyMs: number | null;
}
```

---

## File 8: `frontend/src/shared/types/instrument.ts`

Generic instrument model and CORE_INSTRUMENTS registry.

```ts
/**
 * ===============================================================
 * Generic Instrument Model
 * Layer 0 — Shared Infrastructure
 * ===============================================================
 *
 * Defines a generic instrument model that can represent any
 * tradable asset: Index, Stock, Future, Option, ETF.
 *
 * Instead of hardcoding NIFTY / BANKNIFTY as special cases,
 * we register them as instruments and build the market stream
 * around this generic model. Adding new instruments (stock
 * options, futures, ETFs) becomes a configuration change.
 *
 * ===============================================================
 */

export type InstrumentType = "INDEX" | "STOCK" | "FUTURE" | "OPTION" | "ETF";

export interface Instrument {
  id: string;
  symbol: string;
  type: InstrumentType;
  base?: string;
  strike?: number;
  expiry?: string;
  optionType?: "CE" | "PE";
  lotSize?: number;
  tickSize?: number;
  exchange?: string;
  displayName: string;
  isActive: boolean;
  isTradable: boolean;
}

/** Pre-registered core indices. Always available. */
export const CORE_INSTRUMENTS: Instrument[] = [
  { id: "NIFTY", symbol: "NIFTY", type: "INDEX", displayName: "NIFTY 50", exchange: "NSE", isActive: true, isTradable: false, lotSize: 1, tickSize: 0.05 },
  { id: "BANKNIFTY", symbol: "BANKNIFTY", type: "INDEX", displayName: "BANKNIFTY", exchange: "NSE", isActive: true, isTradable: false, lotSize: 1, tickSize: 0.05 },
  { id: "INDIA_VIX", symbol: "INDIA VIX", type: "INDEX", displayName: "INDIA VIX", exchange: "NSE", isActive: true, isTradable: false, lotSize: 1, tickSize: 0.01 },
];
```

---

## File 9: `frontend/src/shared/theme/colors.ts`

Theme tokens used by the MarketSummary component.

```ts
// ── Status Colors ──
export const COLOR_SUCCESS = "#22C55E";
export const COLOR_DANGER = "#EF4444";
export const COLOR_WARNING = "#F59E0B";

// ── Text Colors ──
export const COLOR_MUTED = "#94A3B8";
export const COLOR_TEXT = "#F8FAFC";
export const COLOR_TEXT_PRIMARY = "#E2E8F0";
export const COLOR_TEXT_WHITE = "#FFFFFF";
export const COLOR_TEXT_SECONDARY = "#CBD5E1";

// ── Surface / Panel Colors ──
export const COLOR_PANEL = "#050A14";
export const COLOR_CARD_BG = "#11151C";
export const COLOR_CARD_BORDER = "#262F3D";
export const COLOR_BORDER = "#1E293B";
export const COLOR_ROW_HOVER = "#0B1220";

// ── Typography Tokens ──
export const FONT_MONO = "'JetBrains Mono', Consolas, monospace";
export const FONT_SIZE_XS = 8;
export const FONT_SIZE_SM = 9;
export const FONT_SIZE_MD = 10;
export const FONT_SIZE_LG = 11;
export const FONT_SIZE_XL = 14;
export const FONT_SIZE_2XL = 16;

// ── Spacing Tokens ──
export const SPACING_XXS = 2;
export const SPACING_XS = 4;
export const SPACING_SM = 6;
export const SPACING_MD = 8;
export const SPACING_LG = 12;
export const SPACING_XL = 16;
export const SPACING_2XL = 18;

// ── Radius Tokens ──
export const RADIUS_SM = 6;
export const RADIUS_MD = 8;
export const RADIUS_LG = 12;
export const RADIUS_XL = 16;
export const RADIUS_FULL = 999;
```

---

## Data Flow Diagram

```
┌──────────────────────────────────────────────────────────────────┐
│                    MarketStreamProvider                          │
│  (React Context — Single Source of Truth)                       │
│                                                                  │
│  ┌────────────────────┐       ┌──────────────────────────────┐   │
│  │ WebSocket (ws)     │       │ HTTP Polling Fallback         │   │
│  │ ws://127.0.0.Now let me read the remaining files I need:

<read_file>
<path>
c:/Users/Romala/algo_trading_v2/frontend/src/shared/components/widget/WidgetContainer.tsx</path>
</read_file>
<read_file>
<path>
c:/Users/Romala/algo_trading_v2/frontend/src/shared/components/widget/WidgetBody.tsx</path>
</read_file>
<read_file>
<path>
c:/Users/Romala/algo_trading_v2/frontend/src/shared/theme/colors.ts</path>
</read_file>
