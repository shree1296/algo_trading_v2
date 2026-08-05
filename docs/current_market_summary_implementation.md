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
  return React.createElement('div', { className: styles.viewportGrid },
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

## File 2: `frontend/src/trading_cockpit/components/MarketSummary/MarketSummary.tsx`

**This is the core component** — renders the 7-column metric grid.

```tsx
import React from 'react';
import { useMarketStreamAnalytics, useMarketStreamConnection } from '../../../shared/hooks/useMarketStream';
import { TrendingUp, TrendingDown, Minus, BarChart3, Shield, Zap, Activity } from 'lucide-react';

function getSentimentColor(sent: string | null): string {
  const s = (sent || '').toLowerCase();
  if (s.includes('bullish')) return '#22C55E';
  if (s.includes('bearish')) return '#EF4444';
  return '#94A3B8';
}

function getRegimeColor(regime: string | null): string {
  const r = (regime || '').toLowerCase();
  if (r.includes('bullish') || r.includes('trending')) return '#22C55E';
  if (r.includes('bearish') || r.includes('distribution')) return '#EF4444';
  return '#F59E0B';
}

function getSentimentIcon(sent: string | null): React.ReactElement {
  const s = (sent || '').toLowerCase();
  if (s.includes('bullish')) return <TrendingUp size={14} className="text-emerald-400" />;
  if (s.includes('bearish')) return <TrendingDown size={14} className="text-rose-400" />;
  return <Minus size={14} className="text-slate-400" />;
}

function Metric(props: {
  icon: React.ReactNode;
  label: string;
  value: string;
  valueColor?: string
}): React.ReactElement {
  return React.createElement('div', {
    style: {
      background: '#11151C', border: '1px solid #262F3D',
      borderRadius: 10, padding: '10px 12px'
    }
  },
    React.createElement('div', { style: { display: 'flex', alignItems: 'center', gap: 4, marginBottom: 4 } },
      React.createElement('span', { style: { display: 'flex' } }, props.icon),
      React.createElement('span', {
        style: {
          color: '#94A3B8', fontSize: 8, fontWeight: 900,
          textTransform: 'uppercase', letterSpacing: '0.06em'
        }
      }, props.label)
    ),
    React.createElement('div', {
      style: {
        color: props.valueColor || '#E2E8F0', fontSize: 14, fontWeight: 900,
        fontFamily: "'JetBrains Mono', Consolas, monospace"
      }
    }, props.value)
  );
}

const MarketSummary: React.FC = () => {
  const niftyAnalytics = useMarketStreamAnalytics('NIFTY');
  const { connectionState } = useMarketStreamConnection();
  const isDisconnected = connectionState === 'disconnected' || connectionState === 'unavailable';

  if (isDisconnected) {
    return React.createElement('section', null,
      React.createElement('div', {
        style: {
          background: '#0B1220', border: '1px solid #1E293B', borderRadius: 12,
          padding: 16, color: '#64748B', fontSize: 10, fontWeight: 700,
          textTransform: 'uppercase', letterSpacing: '0.08em', textAlign: 'center'
        }
      },
        'Waiting for Market Feed\u2026'
      )
    );
  }

  const regime = niftyAnalytics?.regime || null;
  const pcr = niftyAnalytics?.pcr ?? null;
  const maxPain = niftyAnalytics?.maxPain ?? null;
  const sentiment = niftyAnalytics?.sentiment || null;

  const marketRegime = regime || '--';
  const moneyFlow = sentiment && sentiment.toLowerCase().includes('bullish')
    ? 'Positive'
    : sentiment && sentiment.toLowerCase().includes('bearish')
      ? 'Negative'
      : '--';
  const breadth = sentiment && sentiment.toLowerCase().includes('bullish')
    ? 'Strong'
    : sentiment && sentiment.toLowerCase().includes('bearish')
      ? 'Weak'
      : '--';
  const aiBias = sentiment || '--';
  const confidence = pcr != null
    ? (pcr > 1.0 ? 'High' : pcr > 0.7 ? 'Moderate' : 'Low')
    : '--';
  const confidencePct = pcr != null
    ? Math.min(Math.round(pcr * 85), 99)
    : null;

  return React.createElement('section', null,
    // ── Header ──
    React.createElement('div', { style: { display: 'flex', alignItems: 'center', gap: 8, marginBottom: 8 } },
      React.createElement(BarChart3, { size: 14, color: '#94A3B8' }),
      React.createElement('span', {
        style: {
          color: '#F8FAFC', fontSize: 11, fontWeight: 900,
          textTransform: 'uppercase', letterSpacing: '0.12em'
        }
      }, 'Current Market Summary')
    ),

    // ── 7-Column Metric Grid ──
    React.createElement('div', { style: { display: 'grid', gridTemplateColumns: 'repeat(7, 1fr)', gap: 8 } },

      // 1. Market Regime
      React.createElement(Metric, {
        icon: React.createElement(Zap, { size: 14, color: '#F59E0B' }),
        label: 'Market Regime',
        value: marketRegime,
        valueColor: getRegimeColor(regime)
      }),

      // 2. PCR
      React.createElement(Metric, {
        icon: React.createElement(Activity, { size: 14, color: '#A855F7' }),
        label: 'PCR',
        value: pcr !== null ? pcr.toFixed(2) : '--'
      }),

      // 3. Max Pain
      React.createElement(Metric, {
        icon: React.createElement(Shield, { size: 14, color: '#3B82F6' }),
        label: 'Max Pain',
        value: maxPain !== null ? maxPain.toLocaleString() : '--'
      }),

      // 4. Money Flow
      React.createElement(Metric, {
        icon: React.createElement(TrendingUp, { size: 14, color: '#22C55E' }),
        label: 'Money Flow',
        value: moneyFlow,
        valueColor: moneyFlow === 'Positive' ? '#22C55E'
          : moneyFlow === 'Negative' ? '#EF4444'
          : '#94A3B8'
      }),

      // 5. Market Breadth
      React.createElement(Metric, {
        icon: React.createElement(BarChart3, { size: 14, color: '#22C55E' }),
        label: 'Market Breadth',
        value: breadth,
        valueColor: breadth === 'Strong' ? '#22C55E'
          : breadth === 'Weak' ? '#EF4444'
          : '#94A3B8'
      }),

      // 6. AI Market Bias
      React.createElement(Metric, {
        icon: getSentimentIcon(sentiment),
        label: 'AI Market Bias',
        value: aiBias,
        valueColor: aiBias !== '--' ? getSentimentColor(sentiment) : '#94A3B8'
      }),

      // 7. Confidence
      React.createElement(Metric, {
        icon: React.createElement(Zap, { size: 14, color: '#A855F7' }),
        label: 'Confidence',
        value: confidencePct !== null ? confidencePct + '%' : confidence,
        valueColor: confidence === 'High' ? '#22C55E'
          : confidence === 'Moderate' ? '#F59E0B'
          : '#94A3B8'
      })
    ),

    // ── Footer note ──
    React.createElement('div', {
      style: {
        marginTop: 6, color: '#475569', fontSize: 8, fontWeight: 700,
        letterSpacing: '0.04em', textAlign: 'center'
      }
    }, 'No option chain. No strike data. Only summarized intelligence.')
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
                : '--';

// Market Breadth: derived from sentiment
const breadth = sentiment?.toLowerCase().includes('bullish') ? 'Strong'
              : sentiment?.toLowerCase().includes('bearish')  ? 'Weak'
              : '--';

// AI Bias: direct sentiment
const aiBias = sentiment || '--';

// Confidence: derived from PCR
const confidence = pcr > 1.0 ? 'High' : pcr > 0.7 ? 'Moderate' : 'Low';
const confidencePct = Math.min(Math.round(pcr * 85), 99);  // e.g. 0.91 * 85 = 77%
```

---

## File 3: `frontend/src/shared/hooks/useMarketStream.ts`

Consumer hooks that extract data from `MarketStreamProvider` context.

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
import {
  MarketStreamContext,
  type MarketStreamContextValue,
} from "../providers/MarketStreamProvider";
import type {
  MarketTick,
  MarketAnalytics,
  OptionChainSnapshot,
} from "../types/feed";

export function useMarketStream(): MarketStreamContextValue {
  const ctx = useContext(MarketStreamContext);
  if (!ctx) {
    throw new Error(
      "useMarketStream must be used within a <MarketStreamProvider>",
    );
  }
  return ctx;
}

export function useMarketStreamTick(
  instrumentId: string,
): MarketTick | null {
  const { ticks } = useMarketStream();
  return useMemo(
    () => ticks[instrumentId] ?? null,
    [ticks, instrumentId],
  );
}

export function useMarketStreamAnalytics(
  instrumentId: string,
): MarketAnalytics | null {
  const { analytics } = useMarketStream();
  return useMemo(
    () => analytics[instrumentId] ?? null,
    [analytics, instrumentId],
  );
}

export function useMarketStreamOptionChain(
  instrumentId: string,
): OptionChainSnapshot | null {
  const { optionChains } = useMarketStream();
  return useMemo(
    () => optionChains[instrumentId] ?? null,
    [optionChains, instrumentId],
  );
}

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
```

---

## File 4: `frontend/src/shared/types/feed.ts`

Type definitions for market feed data.

```ts
/**
 * ===============================================================
 * Market Feed Types
 * Layer 0 — Shared Infrastructure
 * ===============================================================
 */

import type { ConnectionState } from "./widget-state";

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

export interface FeedMessage {
  type: "tick" | "snapshot" | "analytics" | "option_chain" | "heartbeat";
  instrumentId?: string;
  symbol?: string;
  data: unknown;
  server_ts?: number;
  sequence?: number;
}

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

## File 5: `frontend/src/shared/providers/MarketStreamProvider.tsx`

The provider context that feeds analytics to all consumers. This is the **single source of truth** that receives data from WebSocket (`ws://127.0.0.1:8000/api/v1/ws/index-stream`) and HTTP polling fallback (`/api/v1/market/index-cards`). The analytics extraction and normalization logic is critical here.

### Key: Analytics Normalization

```ts
function normalizeAnalytics(value: unknown): MarketAnalytics | null {
  if (!value || typeof value !== "object") return null;
  const c = value as Record<string, unknown>;
  const pcr = c.pcr ?? null;
  const maxPain = c.max_pain ?? null;
  const spot = c.spot ?? null;
  if (pcr === null && maxPain === null && spot === null && !c.sentiment && !c.regime) {
    return null;
  }
  return {
    instrumentId: String(c.instrumentId ?? c.symbol ?? ""),
    pcr: pcr === null ? null : Number(pcr),
    maxPain: maxPain === null ? null : Number(maxPain),
    atm: Number(c.atm ?? 0),
    spot: spot === null ? 0 : Number(spot),
    // ── Sentiment fallback chain ──
    sentiment: String(c.sentiment ?? c.pcr_sentiment ?? c.flow_bias ?? "NEUTRAL"),
    // ── Regime fallback chain ──
    regime: String(c.regime ?? c.expiry_state ?? "STABLE"),
    chainQuality: (c.chain_quality as Record<string, unknown>) || undefined,
    expiry: (c.expiry as string) ?? null,
    timestamp: Number(c.timestamp ?? Date.now()),
    source: String(c.source ?? "ws"),
  };
}
```

### Key: How Analytics Reaches the Context

**Via WebSocket (snapshot message):**
```ts
if (msg.type === "snapshot") {
  const analyticsData = msg.analytics ?? {};
  const newAnalytics: Record<string, MarketAnalytics> = {};
  for (const [symbol, data] of Object.entries(analyticsData)) {
    const a = normalizeAnalytics({ ...(data as object), instrumentId: symbol, source: "ws" });
    if (a) {
      newAnalytics[symbol] = a;
    }
  }
  setAnalytics((prev) => ({ ...prev, ...newAnalytics }));
}
```

**Via WebSocket (analytics_update message):**
```ts
if (msg.type === "analytics_update") {
  const symbol = msg.symbol as string;
  const analyticsData = normalizeAnalytics({ ...msg.data, instrumentId: symbol, source: "ws" });
  if (!analyticsData) return;
  setAnalytics((prev) => ({ ...prev, [symbol]: analyticsData }));
}
```

**Via HTTP Polling (fallback):**
```ts
const resp = await axios.get(`${API_BASE}/api/v1/market/index-cards`);
const d = resp.data;

// Check for per-symbol analytics key
const analyticsData = d.analytics ?? {};
if (analyticsData && typeof analyticsData === "object") {
  for (const [symbol, data] of Object.entries(analyticsData)) {
    const a = normalizeAnalytics({ ...(data as object), instrumentId: symbol, source: "poll" });
    if (a) newAnalytics[symbol] = a;
  }
} else {
  // Legacy fallback
  const niftyA = normalizeAnalytics({ ...d.niftyAnalytics, instrumentId: "NIFTY", source: "poll" });
  const bankniftyA = normalizeAnalytics({ ...d.bankniftyAnalytics, instrumentId: "BANKNIFTY", source: "poll" });
  if (niftyA) newAnalytics.NIFTY = niftyA;
  if (bankniftyA) newAnalytics.BANKNIFTY = bankniftyA;
}
```

---

## File 6: `frontend/src/shared/types/instrument.ts`

```ts
/** Core instruments that the MarketStreamProvider subscribes to. */
export interface Instrument {
  id: string;
  symbol: string;
  display: string;
  segment: string;
  exchange: string;
}

export const CORE_INSTRUMENTS: Instrument[] = [
  { id: "NIFTY",     symbol: "NIFTY 50",       display: "NIFTY",     segment: "indices", exchange: "NSE" },
  { id: "BANKNIFTY", symbol: "NIFTY BANK",      display: "BANKNIFTY", segment: "indices", exchange: "NSE" },
  { id: "SENSEX",    symbol: "SENSEX",          display: "SENSEX",    segment: "indices", exchange: "BSE" },
  { id: "FINNIFTY",  symbol: "NIFTY FINANCIAL", display: "FINNIFTY",  segment: "indices", exchange: "NSE" },
  { id: "MIDCPNIFTY",symbol: "NIFTY MIDCAP 100",display: "MIDCPNIFTY",segment: "indices", exchange: "NSE" },
  { id: "BANKEX",    symbol: "BSE BANKEX",      display: "BANKEX",    segment: "indices", exchange: "BSE" },
];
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
│  │ ws://127.0.0.1:8000│       │ /api/v1/market/index-cards    │   │
│  │ /api/v1/ws/index-  │       │ (every 1s when WS down)       │   │
│  │ stream             │       │                                │   │
│  └────────┬───────────┘       └──────────────┬───────────────┘   │
│           │                                  │                    │
│           ▼                                  ▼                    │
│  ┌──────────────────────────────────────────────────────────┐    │
│  │                 normalizeAnalytics()                      │    │
│  │     Extracts: pcr, maxPain, atm, spot,                   │    │
│  │               sentiment, regime, expiry                   │    │
│  └──────────────────────────┬───────────────────────────────┘    │
│                             ▼                                     │
│                 analytics: Record<string, MarketAnalytics>       │
│                 state — updated via setAnalytics()                │
└─────────────────────────────────┬────────────────────────────────┘
                                  │
                                  ▼
                    ┌─────────────────────────────┐
                    │   useMarketStreamContext()   │
                    │   React Context Consumer     │
                    └──────────┬──────────────────┘
                               │
                    ┌──────────┴──────────┐
                    │                     │
                    ▼                     ▼
        useMarketStreamAnalytics   useMarketStreamConnection()
        ('NIFTY')                  (connectionState, latency)
                    │                     │
                    └──────────┬──────────┘
                               │
                               ▼
                    ┌──────────────────────┐
                    │   MarketSummary.tsx   │
                    │                      │
                    │  NIFTY Analytics →   │
                    │  ├─ regime ──► Market Regime     │
                    │  ├─ pcr ────► PCR, Confidence    │
                    │  ├─ maxPain ► Max Pain           │
                    │  └─ sentiment ► Money Flow,      │
                    │                Market Breadth,   │
                    │                AI Market Bias    │
                    └──────────────────────┘
```

---

## Value Computation Summary

Given input data:
```json
{
  "pcr": 0.91,
  "maxPain": 24200,
  "sentiment": "Neutral",
  "regime": "NORMAL_EXPIRY"
}
```

| Display Label | Computation | Result |
|---|---|---|
| Market Regime | Direct: `regime` | `NORMAL_EXPIRY` |
| PCR | Direct: `pcr.toFixed(2)` | `0.91` |
| Max Pain | Direct: `maxPain.toLocaleString()` | `24,200` |
| Money Flow | `sentiment.includes('bullish')`? ✗, `includes('bearish')`? ✗ → `'--'` | `--` |
| Market Breadth | `sentiment.includes('bullish')`? ✗, `includes('bearish')`? ✗ → `'--'` | `--` |
| AI Market Bias | Direct: `sentiment || '--'` | `Neutral` |
| Confidence | `Math.min(Math.round(0.91 * 85), 99)` | `77%` |

---

## File Inventory

| # | File | Role |
|---|------|------|
| 1 | `frontend/src/trading_cockpit/TradingCockpit.tsx` | Page layout — renders `<MarketSummary>` |
| 2 | `frontend/src/trading_cockpit/components/MarketSummary/MarketSummary.tsx` | **Core component** — 7-metric grid |
| 3 | `frontend/src/shared/hooks/useMarketStream.ts` | React hooks consuming provider context |
| 4 | `frontend/src/shared/types/feed.ts` | `MarketAnalytics`, `MarketTick`, `OptionChainSnapshot` types |
| 5 | `frontend/src/shared/providers/MarketStreamProvider.tsx` | **SSOT provider** — WebSocket + HTTP polling, analytics normalization |
| 6 | `frontend/src/shared/types/instrument.ts` | `CORE_INSTRUMENTS` array definition |

