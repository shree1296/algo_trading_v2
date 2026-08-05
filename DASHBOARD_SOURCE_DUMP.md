# Dashboard Source Dump

Complete source dump of all files inside `frontend/src/Dashboard`.

> Generated for reference. Note: binary assets (`assets/images/app_logo.png.png`, `assets/images/no_image.png`) are excluded as they are images and cannot be dumped as text.

## File Index

| # | File Path |
|---|-----------|
| 1 | `.eslintrc.json` |
| 2 | `DASHBOARD_BUILD_PLAN.md` |
| 3 | `image-hosts.config.mjs` |
| 4 | `next.config.mjs` |
| 5 | `app/layout.tsx` |
| 6 | `app/not-found.tsx` |
| 7 | `app/page.tsx` |
| 8 | `app/components/ActiveOpportunityPool.tsx` |
| 9 | `app/components/AIInsights.tsx` |
| 10 | `app/components/BottomStatusBar.tsx` |
| 11 | `app/components/CapitalProgressBar.tsx` |
| 12 | `app/components/CapitalStatus.tsx` |
| 13 | `app/components/DashboardHeader.tsx` |
| 14 | `app/components/KeyObjectives.tsx` |
| 15 | `app/components/KpiCardsRow.tsx` |
| 16 | `app/components/LeftContextPanel.tsx` |
| 17 | `app/components/LiveTradingObjective-index.tsx` |
| 18 | `app/components/MiniSparkline.tsx` |
| 19 | `app/components/PipelineStatus.tsx` |
| 20 | `app/components/RealTimeHealthPanel.tsx` |
| 21 | `app/components/RuntimeHealth.tsx` |
| 22 | `app/components/SessionClock.tsx` |
| 23 | `app/components/SessionInfo.tsx` |
| 24 | `app/components/SessionInfoPanel.tsx` |
| 25 | `app/components/StatsRow.tsx` |
| 26 | `app/components/TradingObjectiveSection.tsx` |
| 27 | `hooks/useDashboard.ts` |
| 28 | `providers/DashboardProvider.tsx` |
| 29 | `services/dashboard.service.ts` |
| 30 | `types/dashboard.types.ts` |
| 31 | `styles/dashboard.css` |

---

## 1. `.eslintrc.json`

```json
{"root":true,"extends":["next/core-web-vitals","eslint:recommended","plugin:@typescript-eslint/recommended","plugin:prettier/recommended"],"parser":"@typescript-eslint/parser","plugins":["@typescript-eslint","prettier"],"rules":{"prettier/prettier":["error",{"endOfLine":"auto","singleQuote":true,"semi":true,"tabWidth":2,"printWidth":100,"trailingComma":"es5"}],"@typescript-eslint/no-unused-vars":["warn",{"argsIgnorePattern":"^_","varsIgnorePattern":"^_","caughtErrorsIgnorePattern":"^_"}],"@typescript-eslint/no-explicit-any":"warn","no-console":["warn",{"allow":["warn","error","info"]}]},"ignorePatterns":["node_modules/",".next/","out/","public/"],"env":{"browser":true,"node":true,"es6":true}}
```

---

## 2. `DASHBOARD_BUILD_PLAN.md`

```markdown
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
```

---

## 3. `image-hosts.config.mjs`

```javascript
/**
 * Image Hosts Configuration (add your image hosts here)
 */

export const imageHosts = [
    {
        protocol: 'https',
        hostname: 'images.unsplash.com',
    },
    {
        protocol: 'https',
        hostname: 'images.pexels.com',
    },
    {
        protocol: 'https',
        hostname: 'images.pixabay.com',
    },
    {
        protocol: 'https',
        hostname: 'img.rocket.new',
    },
];
```

---

## 4. `next.config.mjs`

```javascript
import { imageHosts } from './image-hosts.config.mjs';

/** @type {import('next').NextConfig} */
const nextConfig = {
  productionBrowserSourceMaps: true,
  distDir: process.env.DIST_DIR || '.next',
  typescript: {
    ignoreBuildErrors: true,
  },
  eslint: {
    ignoreDuringBuilds: true,
  },
  images: {
    remotePatterns: imageHosts,
    minimumCacheTTL: 60,
    qualities: [75, 85, 100],
  },
  webpack(
    config,
    {
      dev: dev
    }
  ) {
    if (dev) {
      config.module.rules.push({
        test: /\.(jsx|tsx)$/,
        exclude: [/node_modules/],
        use: [{
          loader: '@dhiwise/component-tagger/nextLoader',
        }],
      });
      const ignoredPaths = (process.env.WATCH_IGNORED_PATHS || '')
        .split(',')
        .map((p) => p.trim())
        .filter(Boolean);
      config.watchOptions = {
        ignored: ignoredPaths.length
          ? ignoredPaths.map((p) => `**/${p.replace(/^\/+|\/+$/g, '')}/**`)
          : undefined,
      };
    }
    return config;
  },
};
export default nextConfig;
```

---

## 5. `app/layout.tsx`

```tsx
import React from 'react';
import type { Metadata, Viewport } from 'next';
import { GeistSans } from 'geist/font/sans';
import { GeistMono } from 'geist/font/mono';
import { AppProviders } from '@/providers/AppProviders';
import '../styles/tailwind.css';

export const viewport: Viewport = {
  width: 'device-width',
  initialScale: 1,
};

export const metadata: Metadata = {
  title: 'AITradeDash — Live AI Trading Command Center',
  description: 'Real-time AI trading pipeline dashboard monitoring opportunity flow from market scanning through execution for quantitative traders.',
  icons: {
    icon: [{ url: '/favicon.ico', type: 'image/x-icon' }],
  },
};

export default function RootLayout({
  children,
}: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en" className={`${GeistSans.variable} ${GeistMono.variable}`}>
      <body className={GeistSans.className}>
        <AppProviders>
          {children}
        </AppProviders>

        <script type="module" async src="https://static.rocket.new/rocket-web.js?_cfg=https%3A%2F%2Faitradedas3921back.builtwithrocket.new&_be=https%3A%2F%2Fappanalytics.rocket.new&_v=0.1.20" />
        <script type="module" defer src="https://static.rocket.new/rocket-shot.js?v=0.0.2" /></body>
    </html>
  );
}
```

---

## 6. `app/not-found.tsx`

```tsx
'use client';

import React from 'react';
import { useRouter } from 'next/navigation';
import Icon from '@/components/ui/AppIcon';

export default function NotFound() {
    const router = useRouter();

    const handleGoHome = () => {
        router?.push('/');
    };

    const handleGoBack = () => {
        if (typeof window !== 'undefined') {
            window.history?.back();
        }
    };

    return (
        <div className="min-h-screen flex flex-col items-center justify-center bg-background p-4">
            <div className="text-center max-w-md">
                <div className="flex justify-center mb-6">
                    <div className="relative">
                        <h1 className="text-9xl font-bold text-primary opacity-20">404</h1>
                    </div>
                </div>

                <h2 className="text-2xl font-medium text-onBackground mb-2">Page Not Found</h2>
                <p className="text-onBackground/70 mb-8">
                    The page you're looking for doesn't exist. Let's get you back!
                </p>

                <div className="flex flex-col sm:flex-row gap-4 justify-center">
                    <button
                        onClick={handleGoBack}
                        className="inline-flex items-center justify-center gap-2 bg-primary text-primary-foreground px-6 py-3 rounded-lg font-medium hover:bg-primary/90 transition-colors duration-200"
                    >
                        <Icon name="ArrowLeftIcon" size={16} />
                        Go Back
                    </button>

                    <button
                        onClick={handleGoHome}
                        className="inline-flex items-center justify-center gap-2 border border-border bg-background text-foreground px-6 py-3 rounded-lg font-medium hover:bg-accent hover:text-accent-foreground transition-colors duration-200"
                    >
                        <Icon name="HomeIcon" size={16} />
                        Back to Home
                    </button>
                </div>
            </div>
        </div>
    );
}
```

---

## 7. `app/page.tsx`

```tsx
import React from 'react';
import KpiCardsRow from '@/app/components/KpiCardsRow';
import TradingObjectiveSection from '@/app/components/TradingObjectiveSection';
import StatsRow from '@/app/components/StatsRow';
import BottomPanels from '@/app/components/BottomPanels';
import ActiveOpportunityPool from '@/app/components/ActiveOpportunityPool';
import AppNav from '@/components/AppNav';

export default function LiveAITradingDashboard() {
  return (
    <div className="min-h-screen bg-background text-foreground">
      <AppNav />
      <main className="w-full max-w-screen-2xl mx-auto px-4 lg:px-6 xl:px-8 2xl:px-10 py-4 space-y-4">
        {/* 1. Top KPI Row */}
        <KpiCardsRow />

        {/* 2. Live AI Trading Objective Section */}
        <TradingObjectiveSection />

        {/* 3. Stats Row with Sparklines */}
        <StatsRow />

        {/* 4. Bottom 4 Panels */}
        <BottomPanels />

        {/* 5. Active Opportunity Pool */}
        <ActiveOpportunityPool />
      </main>
    </div>
  );
}
```

---

## 8. `app/components/ActiveOpportunityPool.tsx`

```tsx
'use client';
import React, { useState } from 'react';

interface Opportunity {
  rank: number;
  rankChange: number;
  symbol: string;
  exchange: string;
  type: 'STOCK' | 'INDEX OPTION' | 'FUTURES' | 'ETF';
  direction: 'BUY' | 'SELL';
  strategy: string;
  strategyTag: string;
  score: number;
  probability: number;
  probLabel: string;
  ev: number;
  capitalReq: number;
  qty: number;
  status: 'ALLOCATED' | 'RISK APPROVED' | 'WAITING CAPITAL' | 'WATCHLIST';
  updatedTime: string;
  updatedAgo: string;
  starred: boolean;
}

const opportunities: Opportunity[] = [
  { rank: 1, rankChange: 2, symbol: 'RELIANCE', exchange: 'NSE', type: 'STOCK', direction: 'BUY', strategy: 'EMA + RSI', strategyTag: 'Momentum', score: 97, probability: 94, probLabel: 'High', ev: 3.42, capitalReq: 30000, qty: 15, status: 'ALLOCATED', updatedTime: '09:24:15', updatedAgo: '2s ago', starred: false },
  { rank: 2, rankChange: 1, symbol: 'NIFTY 25 MAY 25000 CE', exchange: 'NFO', type: 'INDEX OPTION', direction: 'BUY', strategy: 'PCR + Breakout', strategyTag: 'Options Flow', score: 96, probability: 93, probLabel: 'Very High', ev: 5.12, capitalReq: 25000, qty: 50, status: 'RISK APPROVED', updatedTime: '09:24:10', updatedAgo: '7s ago', starred: false },
  { rank: 3, rankChange: -1, symbol: 'INFY', exchange: 'NSE', type: 'STOCK', direction: 'BUY', strategy: 'Breakout + Vol', strategyTag: 'Momentum', score: 90, probability: 88, probLabel: 'High', ev: 2.81, capitalReq: 20000, qty: 25, status: 'WAITING CAPITAL', updatedTime: '09:23:58', updatedAgo: '19s ago', starred: false },
  { rank: 4, rankChange: 0, symbol: 'BANKNIFTY 25 MAY 49000 PE', exchange: 'NFO', type: 'INDEX OPTION', direction: 'SELL', strategy: 'Gamma + OI', strategyTag: 'Options Flow', score: 88, probability: 86, probLabel: 'High', ev: 3.01, capitalReq: 18000, qty: 40, status: 'RISK APPROVED', updatedTime: '09:23:41', updatedAgo: '36s ago', starred: false },
  { rank: 5, rankChange: 3, symbol: 'TCS', exchange: 'NSE', type: 'STOCK', direction: 'BUY', strategy: 'Trend Following', strategyTag: 'Momentum', score: 84, probability: 83, probLabel: 'Med', ev: 2.21, capitalReq: 15000, qty: 10, status: 'WAITING CAPITAL', updatedTime: '09:23:32', updatedAgo: '45s ago', starred: false },
  { rank: 6, rankChange: -2, symbol: 'HDFCBANK', exchange: 'NSE', type: 'STOCK', direction: 'SELL', strategy: 'Reversal + RSI', strategyTag: 'Reversal', score: 79, probability: 78, probLabel: 'Med', ev: 1.91, capitalReq: 12000, qty: 8, status: 'WATCHLIST', updatedTime: '09:23:15', updatedAgo: '1m ago', starred: false },
  { rank: 7, rankChange: 0, symbol: 'NIFTY 25 MAY 24800 PE', exchange: 'NFO', type: 'INDEX OPTION', direction: 'BUY', strategy: 'Support + PCR', strategyTag: 'Options Flow', score: 76, probability: 76, probLabel: 'Med', ev: 1.72, capitalReq: 10000, qty: 30, status: 'WATCHLIST', updatedTime: '09:23:02', updatedAgo: '1m ago', starred: true },
  { rank: 8, rankChange: 1, symbol: 'LT', exchange: 'NSE', type: 'STOCK', direction: 'BUY', strategy: 'Breakout', strategyTag: 'Momentum', score: 72, probability: 72, probLabel: 'Med', ev: 1.63, capitalReq: 10000, qty: 12, status: 'WATCHLIST', updatedTime: '09:22:55', updatedAgo: '1m ago', starred: false },
];

const typeColors: Record<string, string> = {
  'STOCK': 'bg-[#1a3a2a] text-[#4ade80] border border-[#4ade80]/30',
  'INDEX OPTION': 'bg-[#1a2a3a] text-[#60a5fa] border border-[#60a5fa]/30',
  'FUTURES': 'bg-[#2a1a3a] text-[#c084fc] border border-[#c084fc]/30',
  'ETF': 'bg-[#2a2a1a] text-[#fbbf24] border border-[#fbbf24]/30',
};

const statusColors: Record<string, string> = {
  'ALLOCATED': 'text-[#4ade80]',
  'RISK APPROVED': 'text-[#60a5fa]',
  'WAITING CAPITAL': 'text-[#fbbf24]',
  'WATCHLIST': 'text-[#94a3b8]',
};

const scoreColor = (score: number) => {
  if (score >= 90) return '#4ade80';
  if (score >= 80) return '#a3e635';
  if (score >= 70) return '#fbbf24';
  return '#f87171';
};

function ScoreCircle({ score }: { score: number }) {
  const color = scoreColor(score);
  const r = 16;
  const circ = 2 * Math.PI * r;
  const dash = (score / 100) * circ;
  return (
    <div className="relative w-10 h-10 flex items-center justify-center">
      <svg width="40" height="40" className="absolute inset-0 -rotate-90">
        <circle cx="20" cy="20" r={r} fill="none" stroke="#1e293b" strokeWidth="3" />
        <circle cx="20" cy="20" r={r} fill="none" stroke={color} strokeWidth="3"
          strokeDasharray={`${dash} ${circ}`} strokeLinecap="round" />
      </svg>
      <span className="text-[11px] font-bold relative z-10" style={{ color }}>{score}</span>
    </div>
  );
}

function ScoreBar({ value, max = 100, color = '#4ade80' }: { value: number; max?: number; color?: string }) {
  return (
    <div className="flex items-center gap-2">
      <div className="flex-1 h-1.5 bg-[#1e293b] rounded-full overflow-hidden">
        <div className="h-full rounded-full" style={{ width: `${(value / max) * 100}%`, backgroundColor: color }} />
      </div>
      <span className="text-xs text-[#94a3b8] w-12 text-right">{value}/{max}</span>
    </div>
  );
}

// Simple candlestick-style price chart using SVG
function PriceChart() {
  const candles = [
    { o: 60, h: 70, l: 55, c: 65 }, { o: 65, h: 75, l: 60, c: 70 },
    { o: 70, h: 80, l: 65, c: 68 }, { o: 68, h: 78, l: 63, c: 75 },
    { o: 75, h: 85, l: 70, c: 80 }, { o: 80, h: 90, l: 75, c: 85 },
    { o: 85, h: 95, l: 80, c: 82 }, { o: 82, h: 92, l: 77, c: 88 },
    { o: 88, h: 98, l: 83, c: 95 }, { o: 95, h: 105, l: 90, c: 100 },
    { o: 100, h: 110, l: 95, c: 105 }, { o: 105, h: 115, l: 100, c: 108 },
    { o: 108, h: 118, l: 103, c: 112 }, { o: 112, h: 122, l: 107, c: 118 },
    { o: 118, h: 128, l: 113, c: 115 }, { o: 115, h: 125, l: 110, c: 120 },
  ];
  const w = 280, h = 80;
  const cw = w / candles.length;
  const minV = 50, maxV = 135, range = maxV - minV;
  const toY = (v: number) => h - ((v - minV) / range) * h;

  // EMA lines (simplified)
  const ema20Points = candles.map((c, i) => `${i * cw + cw / 2},${toY((c.o + c.c) / 2 + 5)}`).join(' ');
  const ema50Points = candles.map((c, i) => `${i * cw + cw / 2},${toY((c.o + c.c) / 2 - 5)}`).join(' ');

  return (
    <svg width="100%" viewBox={`0 0 ${w} ${h}`} className="overflow-visible">
      {candles.map((c, i) => {
        const x = i * cw + cw / 2;
        const bull = c.c >= c.o;
        const color = bull ? '#4ade80' : '#f87171';
        const bodyTop = toY(Math.max(c.o, c.c));
        const bodyH = Math.max(1, Math.abs(toY(c.o) - toY(c.c)));
        return (
          <g key={i}>
            <line x1={x} y1={toY(c.h)} x2={x} y2={toY(c.l)} stroke={color} strokeWidth="0.8" />
            <rect x={x - cw * 0.3} y={bodyTop} width={cw * 0.6} height={bodyH} fill={color} rx="0.5" />
          </g>
        );
      })}
      <polyline points={ema20Points} fill="none" stroke="#60a5fa" strokeWidth="1.2" strokeDasharray="2,1" />
      <polyline points={ema50Points} fill="none" stroke="#fbbf24" strokeWidth="1.2" strokeDasharray="2,1" />
    </svg>
  );
}

export default function ActiveOpportunityPool() {
  const [selectedRow, setSelectedRow] = useState<Opportunity>(opportunities[0]);
  const [activeTab, setActiveTab] = useState<'OVERVIEW' | 'ANALYSIS' | 'RISK' | 'CAPITAL' | 'HISTORY'>('OVERVIEW');
  const [assetType, setAssetType] = useState('All');
  const [direction, setDirection] = useState('All');
  const [strategy, setStrategy] = useState('All');
  const [regime, setRegime] = useState('All');

  const kpis = [
    { label: 'TOTAL OPPORTUNITIES', value: '16', sub: 'In Pool', icon: (
      <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="#60a5fa" strokeWidth="1.6"><circle cx="12" cy="12" r="3"/><path d="M12 2v3M12 19v3M2 12h3M19 12h3" strokeLinecap="round"/><path d="M4.93 4.93l2.12 2.12M16.95 16.95l2.12 2.12M4.93 19.07l2.12-2.12M16.95 7.05l2.12-2.12" strokeLinecap="round"/></svg>
    ), color: '#60a5fa' },
    { label: 'TRADABLE', value: '7', sub: 'Risk Approved', icon: (
      <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="#4ade80" strokeWidth="1.6"><rect x="3" y="3" width="7" height="7" rx="1"/><rect x="14" y="3" width="7" height="7" rx="1"/><rect x="3" y="14" width="7" height="7" rx="1"/><rect x="14" y="14" width="7" height="7" rx="1"/></svg>
    ), color: '#4ade80' },
    { label: 'ALLOCATED', value: '4', sub: 'Capital Reserved', icon: (
      <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="#c084fc" strokeWidth="1.6"><path d="M3 3v18h18"/><path d="M7 16l4-4 4 4 4-4" strokeLinecap="round" strokeLinejoin="round"/></svg>
    ), color: '#c084fc' },
    { label: 'ORDERS PENDING', value: '2', sub: 'Awaiting Execution', icon: (
      <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="#fbbf24" strokeWidth="1.6"><circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 3" strokeLinecap="round"/></svg>
    ), color: '#fbbf24' },
    { label: 'SCANNERS ACTIVE', value: '8', sub: 'Running', icon: (
      <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="#60a5fa" strokeWidth="1.6"><circle cx="11" cy="11" r="8"/><path d="M21 21l-4.35-4.35" strokeLinecap="round"/></svg>
    ), color: '#60a5fa' },
  ];

  const assetTabs = ['STOCKS', 'STOCK OPTIONS', 'INDEX OPTIONS', 'FUTURES', 'ETF'];

  return (
    <div className="section-card overflow-hidden">
      {/* Section Header */}
      <div className="flex items-center justify-between px-5 py-3 border-b border-border">
        <div className="flex items-center gap-3">
          <span className="text-sm font-700 text-foreground tracking-wide uppercase">Active Opportunity Pool</span>
          <span className="bg-[#1e293b] text-[#60a5fa] text-xs font-bold px-2 py-0.5 rounded">16</span>
          <div className="live-badge">
            <span className="pulse-dot inline-block w-[6px] h-[6px] rounded-full bg-live-green" />
            LIVE
          </div>
          <span className="text-xs text-[#64748b] hidden md:block">Unified view of all AI-identified opportunities competing for capital allocation</span>
        </div>
        <div className="flex items-center gap-2">
          <div className="flex items-center gap-1.5 bg-[#0f172a] border border-[#1e293b] rounded px-3 py-1.5">
            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="#64748b" strokeWidth="2"><circle cx="11" cy="11" r="8"/><path d="M21 21l-4.35-4.35" strokeLinecap="round"/></svg>
            <span className="text-xs text-[#64748b]">Search symbol / strategy...</span>
          </div>
          <button className="flex items-center gap-1.5 bg-[#0f172a] border border-[#1e293b] rounded px-3 py-1.5 text-xs text-[#94a3b8] hover:border-[#334155]">
            <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><line x1="4" y1="6" x2="20" y2="6"/><line x1="8" y1="12" x2="16" y2="12"/><line x1="12" y1="18" x2="12" y2="18"/></svg>
            Filters
          </button>
          <button className="flex items-center gap-1.5 bg-[#0f172a] border border-[#1e293b] rounded px-3 py-1.5 text-xs text-[#94a3b8] hover:border-[#334155]">
            <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><rect x="3" y="3" width="7" height="7"/><rect x="14" y="3" width="7" height="7"/><rect x="3" y="14" width="7" height="7"/><rect x="14" y="14" width="7" height="7"/></svg>
            Columns
          </button>
        </div>
      </div>

      {/* KPI Cards Row */}
      <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 border-b border-border">
        {kpis.map((kpi, i) => (
          <div key={i} className="flex items-center gap-3 px-4 py-3 border-r border-border last:border-r-0">
            <div className="p-1.5 rounded-lg bg-[#0f172a]">{kpi.icon}</div>
            <div>
              <div className="text-[10px] text-[#64748b] uppercase tracking-wider font-600">{kpi.label}</div>
              <div className="text-xl font-800 leading-tight" style={{ color: kpi.color }}>{kpi.value}</div>
              <div className="text-[10px] text-[#64748b]">{kpi.sub}</div>
            </div>
          </div>
        ))}
        {/* Universe Coverage */}
        <div className="flex items-center justify-between px-4 py-3">
          <div>
            <div className="text-[10px] text-[#64748b] uppercase tracking-wider font-600">UNIVERSE COVERAGE</div>
            <div className="text-xl font-800 text-[#4ade80] leading-tight">78%</div>
            <div className="text-[10px] text-[#64748b]">2,148 / 2,750</div>
          </div>
          <svg width="44" height="44" className="-rotate-90">
            <circle cx="22" cy="22" r="18" fill="none" stroke="#1e293b" strokeWidth="3.5" />
            <circle cx="22" cy="22" r="18" fill="none" stroke="#4ade80" strokeWidth="3.5"
              strokeDasharray={`${(78 / 100) * 2 * Math.PI * 18} ${2 * Math.PI * 18}`} strokeLinecap="round" />
          </svg>
        </div>
      </div>

      {/* Filter Bar */}
      <div className="flex flex-wrap items-center gap-3 px-5 py-3 border-b border-border bg-[#080c14]">
        <div className="flex items-center gap-2">
          <span className="text-[10px] text-[#64748b] uppercase tracking-wider">ASSET TYPE</span>
          <select value={assetType} onChange={e => setAssetType(e.target.value)}
            className="bg-[#0f172a] border border-[#1e293b] text-xs text-[#94a3b8] rounded px-2 py-1 outline-none">
            <option>All</option><option>STOCK</option><option>INDEX OPTION</option><option>FUTURES</option><option>ETF</option>
          </select>
        </div>
        <div className="flex items-center gap-1.5 flex-wrap">
          {assetTabs.map(tab => (
            <button key={tab} onClick={() => setAssetType(tab)}
              className={`text-[10px] font-600 px-2.5 py-1 rounded border transition-colors ${assetType === tab ? 'bg-[#1e293b] border-[#334155] text-white' : 'border-[#1e293b] text-[#64748b] hover:border-[#334155]'}`}>
              <span className={`inline-block w-1.5 h-1.5 rounded-full mr-1 ${tab === 'STOCKS' ? 'bg-[#4ade80]' : tab === 'STOCK OPTIONS' ? 'bg-[#60a5fa]' : tab === 'INDEX OPTIONS' ? 'bg-[#fbbf24]' : tab === 'FUTURES' ? 'bg-[#c084fc]' : 'bg-[#22d3ee]'}`} />
              {tab}
            </button>
          ))}
        </div>
        <div className="flex items-center gap-2 ml-auto">
          {[['DIRECTION', direction, setDirection], ['STRATEGY', strategy, setStrategy], ['REGIME', regime, setRegime]].map(([label, val, setter]) => (
            <div key={label as string} className="flex items-center gap-1.5">
              <span className="text-[10px] text-[#64748b] uppercase">{label as string}</span>
              <select value={val as string} onChange={e => (setter as (v: string) => void)(e.target.value)}
                className="bg-[#0f172a] border border-[#1e293b] text-xs text-[#94a3b8] rounded px-2 py-1 outline-none">
                <option>All</option>
              </select>
            </div>
          ))}
          <button className="text-[10px] text-[#60a5fa] border border-[#1e3a5f] rounded px-2.5 py-1 hover:bg-[#1e3a5f]/30">CLEAR ALL</button>
        </div>
      </div>

      {/* Main Content: Table + Detail Panel */}
      <div className="flex divide-x divide-border">
        {/* Table */}
        <div className="flex-1 overflow-x-auto min-w-0">
          <table className="w-full text-xs">
            <thead>
              <tr className="border-b border-border bg-[#080c14]">
                {['RANK', 'SYMBOL ↕', 'TYPE', 'DIRECTION', 'STRATEGY', 'SCORE ↓', 'PROB.', 'EV (₹)', 'CAPITAL REQ.', 'STATUS', 'UPDATED'].map(col => (
                  <th key={col} className="px-3 py-2.5 text-left text-[10px] font-600 text-[#64748b] uppercase tracking-wider whitespace-nowrap">{col}</th>
                ))}
                <th className="px-3 py-2.5 w-6" />
              </tr>
            </thead>
            <tbody>
              {opportunities.map((opp) => {
                const isSelected = selectedRow.rank === opp.rank;
                return (
                  <tr key={opp.rank} onClick={() => setSelectedRow(opp)}
                    className={`border-b border-border cursor-pointer transition-colors ${isSelected ? 'bg-[#0f1e2e]' : 'hover:bg-[#0a1020]'}`}>
                    {/* Rank */}
                    <td className="px-3 py-2.5">
                      <div className="flex items-center gap-1.5">
                        <span className="w-6 h-6 flex items-center justify-center bg-[#1e293b] rounded text-[11px] font-700 text-[#94a3b8]">{opp.rank}</span>
                        {opp.rankChange !== 0 && (
                          <span className={`text-[9px] font-600 ${opp.rankChange > 0 ? 'text-[#4ade80]' : 'text-[#f87171]'}`}>
                            {opp.rankChange > 0 ? '↑' : '↓'}{Math.abs(opp.rankChange)}
                          </span>
                        )}
                      </div>
                    </td>
                    {/* Symbol */}
                    <td className="px-3 py-2.5">
                      <div className="flex items-center gap-1.5">
                        <button onClick={e => e.stopPropagation()} className={`text-[#64748b] hover:text-[#fbbf24] ${opp.starred ? 'text-[#fbbf24]' : ''}`}>
                          <svg width="11" height="11" viewBox="0 0 24 24" fill={opp.starred ? 'currentColor' : 'none'} stroke="currentColor" strokeWidth="2"><polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2"/></svg>
                        </button>
                        <div>
                          <div className="font-700 text-[#e2e8f0] text-[11px] leading-tight">{opp.symbol}</div>
                          <div className="text-[9px] text-[#64748b]">{opp.exchange}</div>
                        </div>
                      </div>
                    </td>
                    {/* Type */}
                    <td className="px-3 py-2.5">
                      <span className={`text-[9px] font-700 px-1.5 py-0.5 rounded uppercase ${typeColors[opp.type]}`}>{opp.type}</span>
                    </td>
                    {/* Direction */}
                    <td className="px-3 py-2.5">
                      <span className={`font-700 text-[11px] ${opp.direction === 'BUY' ? 'text-[#4ade80]' : 'text-[#f87171]'}`}>
                        {opp.direction} {opp.direction === 'BUY' ? '↑' : '↓'}
                      </span>
                    </td>
                    {/* Strategy */}
                    <td className="px-3 py-2.5">
                      <div className="font-600 text-[#e2e8f0] text-[11px]">{opp.strategy}</div>
                      <div className="text-[9px] text-[#64748b]">{opp.strategyTag}</div>
                    </td>
                    {/* Score */}
                    <td className="px-3 py-2.5">
                      <ScoreCircle score={opp.score} />
                    </td>
                    {/* Probability */}
                    <td className="px-3 py-2.5">
                      <div className="font-700 text-[#e2e8f0] text-[11px]">{opp.probability}%</div>
                      <div className="w-16 h-1 bg-[#1e293b] rounded-full mt-1 overflow-hidden">
                        <div className="h-full rounded-full bg-[#4ade80]" style={{ width: `${opp.probability}%` }} />
                      </div>
                      <div className={`text-[9px] mt-0.5 ${opp.probLabel === 'Very High' || opp.probLabel === 'High' ? 'text-[#4ade80]' : 'text-[#fbbf24]'}`}>{opp.probLabel}</div>
                    </td>
                    {/* EV */}
                    <td className="px-3 py-2.5 font-600 text-[#e2e8f0] text-[11px]">{opp.ev}</td>
                    {/* Capital Req */}
                    <td className="px-3 py-2.5">
                      <div className="font-600 text-[#e2e8f0] text-[11px]">₹{opp.capitalReq.toLocaleString('en-IN')}</div>
                      <div className="text-[9px] text-[#64748b]">Qty: {opp.qty}</div>
                    </td>
                    {/* Status */}
                    <td className="px-3 py-2.5">
                      <span className={`font-700 text-[10px] ${statusColors[opp.status]}`}>{opp.status}</span>
                      {opp.status === 'RISK APPROVED' && <div className="text-[9px] text-[#64748b]">Ready</div>}
                    </td>
                    {/* Updated */}
                    <td className="px-3 py-2.5">
                      <div className="text-[10px] text-[#94a3b8] font-mono">{opp.updatedTime}</div>
                      <div className="text-[9px] text-[#64748b]">{opp.updatedAgo}</div>
                    </td>
                    <td className="px-2 py-2.5">
                      <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="#64748b" strokeWidth="2"><path d="M9 18l6-6-6-6" strokeLinecap="round" strokeLinejoin="round"/></svg>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
          {/* Pagination */}
          <div className="flex items-center justify-between px-5 py-3 border-t border-border bg-[#080c14]">
            <span className="text-xs text-[#64748b]">Showing 1 to 16 of 16 opportunities</span>
            <div className="flex items-center gap-1.5">
              <button className="w-7 h-7 flex items-center justify-center rounded border border-[#1e293b] text-[#64748b] hover:border-[#334155]">
                <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><path d="M11 17l-5-5 5-5M18 17l-5-5 5-5" strokeLinecap="round" strokeLinejoin="round"/></svg>
              </button>
              <button className="w-7 h-7 flex items-center justify-center rounded border border-[#1e293b] text-[#64748b] hover:border-[#334155]">
                <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><path d="M15 18l-6-6 6-6" strokeLinecap="round" strokeLinejoin="round"/></svg>
              </button>
              <button className="w-7 h-7 flex items-center justify-center rounded bg-[#1e3a5f] border border-[#3b82f6] text-[#60a5fa] text-xs font-700">1</button>
              <button className="w-7 h-7 flex items-center justify-center rounded border border-[#1e293b] text-[#64748b] hover:border-[#334155]">
                <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><path d="M9 18l6-6-6-6" strokeLinecap="round" strokeLinejoin="round"/></svg>
              </button>
              <button className="w-7 h-7 flex items-center justify-center rounded border border-[#1e293b] text-[#64748b] hover:border-[#334155]">
                <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><path d="M13 17l5-5-5-5M6 17l5-5-5-5" strokeLinecap="round" strokeLinejoin="round"/></svg>
              </button>
            </div>
            <div className="flex items-center gap-2">
              <span className="text-xs text-[#64748b]">Rows per page:</span>
              <select className="bg-[#0f172a] border border-[#1e293b] text-xs text-[#94a3b8] rounded px-2 py-1 outline-none">
                <option>25</option><option>50</option><option>100</option>
              </select>
            </div>
          </div>
        </div>

        {/* Right Detail Panel */}
        <div className="w-[340px] xl:w-[380px] flex-shrink-0 flex flex-col bg-[#080c14]">
          {/* Panel Header */}
          <div className="flex items-center justify-between px-4 py-3 border-b border-border">
            <div className="flex items-center gap-2">
              <svg width="14" height="14" viewBox="0 0 24 24" fill="#fbbf24" stroke="#fbbf24" strokeWidth="1"><polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2"/></svg>
              <div>
                <div className="font-800 text-[#e2e8f0] text-sm leading-tight">{selectedRow.symbol}</div>
                <div className="text-[10px] text-[#64748b]">{selectedRow.exchange} · {selectedRow.type}</div>
              </div>
            </div>
            <div className="flex items-center gap-2">
              <span className={`text-xs font-700 px-2 py-0.5 rounded ${selectedRow.direction === 'BUY' ? 'bg-[#1a3a2a] text-[#4ade80] border border-[#4ade80]/30' : 'bg-[#3a1a1a] text-[#f87171] border border-[#f87171]/30'}`}>{selectedRow.direction}</span>
              <div className="relative w-9 h-9 flex items-center justify-center">
                <svg width="36" height="36" className="absolute inset-0 -rotate-90">
                  <circle cx="18" cy="18" r="14" fill="none" stroke="#1e293b" strokeWidth="2.5" />
                  <circle cx="18" cy="18" r="14" fill="none" stroke={scoreColor(selectedRow.score)} strokeWidth="2.5"
                    strokeDasharray={`${(selectedRow.score / 100) * 2 * Math.PI * 14} ${2 * Math.PI * 14}`} strokeLinecap="round" />
                </svg>
                <span className="text-[11px] font-800 relative z-10" style={{ color: scoreColor(selectedRow.score) }}>{selectedRow.score}</span>
              </div>
              <button className="text-[#64748b] hover:text-[#94a3b8]">
                <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>
              </button>
            </div>
          </div>

          {/* Tabs */}
          <div className="flex border-b border-border px-4">
            {(['OVERVIEW', 'ANALYSIS', 'RISK', 'CAPITAL', 'HISTORY'] as const).map(tab => (
              <button key={tab} onClick={() => setActiveTab(tab)}
                className={`text-[10px] font-600 px-3 py-2.5 border-b-2 transition-colors ${activeTab === tab ? 'border-[#60a5fa] text-[#60a5fa]' : 'border-transparent text-[#64748b] hover:text-[#94a3b8]'}`}>
                {tab}
              </button>
            ))}
          </div>

          {/* Panel Body */}
          <div className="flex-1 overflow-y-auto p-4 space-y-4">
            {activeTab === 'OVERVIEW' && (
              <>
                {/* Score Breakdown + Market Context */}
                <div className="grid grid-cols-2 gap-4">
                  <div>
                    <div className="text-[10px] font-700 text-[#94a3b8] uppercase mb-2">Score Breakdown</div>
                    <div className="space-y-2">
                      {[['Probability', 94], ['Brain Score', 91], ['Liquidity', 96], ['Trend Strength', 93], ['Risk Reward', 92]].map(([label, val]) => (
                        <div key={label as string}>
                          <div className="text-[10px] text-[#64748b] mb-0.5">{label as string}</div>
                          <ScoreBar value={val as number} color="#4ade80" />
                        </div>
                      ))}
                    </div>
                    <div className="mt-3 pt-3 border-t border-border flex items-center justify-between">
                      <span className="text-[10px] text-[#94a3b8] font-600">Overall Score</span>
                      <span className="font-800 text-[#4ade80]">{selectedRow.score}/100</span>
                    </div>
                  </div>
                  <div>
                    <div className="text-[10px] font-700 text-[#94a3b8] uppercase mb-2">Market Context</div>
                    <div className="space-y-2">
                      {[['Regime', 'TRENDING', '#4ade80'], ['Volatility', 'NORMAL', '#fbbf24'], ['Volume', 'HIGH', '#4ade80'], ['Market Breadth', 'POSITIVE', '#4ade80'], ['Sentiment', 'BULLISH', '#4ade80']].map(([label, val, color]) => (
                        <div key={label as string} className="flex items-center justify-between">
                          <span className="text-[10px] text-[#64748b]">{label as string}</span>
                          <span className="text-[10px] font-700" style={{ color: color as string }}>{val as string}</span>
                        </div>
                      ))}
                    </div>
                  </div>
                </div>

                {/* Price Chart */}
                <div>
                  <div className="flex items-center justify-between mb-2">
                    <span className="text-[10px] font-700 text-[#94a3b8] uppercase">Price Chart (15m)</span>
                    <div className="flex items-center gap-3">
                      <span className="flex items-center gap-1 text-[9px] text-[#60a5fa]"><span className="w-3 h-0.5 bg-[#60a5fa] inline-block" /> EMA20</span>
                      <span className="flex items-center gap-1 text-[9px] text-[#fbbf24]"><span className="w-3 h-0.5 bg-[#fbbf24] inline-block" /> EMA50</span>
                    </div>
                  </div>
                  <div className="bg-[#0a0e1a] rounded-lg p-2 border border-[#1e293b]">
                    <div className="flex justify-between text-[9px] text-[#64748b] mb-1">
                      <span>2,960</span><span>2,940</span><span>2,920</span><span>2,900</span><span>2,880</span>
                    </div>
                    <PriceChart />
                    <div className="flex justify-between text-[9px] text-[#64748b] mt-1">
                      <span>10:00</span><span>12:00</span><span>14:00</span><span>15:30</span>
                    </div>
                  </div>
                </div>

                {/* Key Levels */}
                <div>
                  <div className="text-[10px] font-700 text-[#94a3b8] uppercase mb-2">Key Levels</div>
                  <div className="grid grid-cols-2 gap-x-4 gap-y-1.5">
                    {[
                      ['Support', '2,915.00', '#4ade80'], ['Resistance', '2,975.00', '#f87171'],
                      ['Stop Loss', '2,895.00', '#fbbf24'], ['Target 1', '2,955.00', '#4ade80'],
                      ['Target 2', '2,985.00', '#4ade80'],
                    ].map(([label, val, color]) => (
                      <div key={label as string} className="flex items-center justify-between">
                        <span className="flex items-center gap-1 text-[10px] text-[#64748b]">
                          <span className="w-1.5 h-1.5 rounded-full inline-block" style={{ backgroundColor: color as string }} />
                          {label as string}
                        </span>
                        <span className="text-[10px] font-600 text-[#e2e8f0]">{val as string}</span>
                      </div>
                    ))}
                  </div>
                </div>
              </>
            )}
            {activeTab !== 'OVERVIEW' && (
              <div className="flex items-center justify-center h-32 text-[#64748b] text-xs">
                {activeTab} data for {selectedRow.symbol}
              </div>
            )}
          </div>

          {/* Action Buttons */}
          <div className="grid grid-cols-2 gap-2 p-4 border-t border-border">
            <button className="py-2.5 rounded-lg bg-[#1e3a5f] border border-[#3b82f6] text-[#60a5fa] text-xs font-700 hover:bg-[#1e4a7f] transition-colors">
              VIEW DETAILS
            </button>
            <button className="py-2.5 rounded-lg bg-[#1a3a2a] border border-[#4ade80] text-[#4ade80] text-xs font-700 hover:bg-[#1a4a2a] transition-colors">
              ALLOCATE CAPITAL
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
```

---

## 9. `app/components/AIInsights.tsx`

```tsx
import React from 'react';

const insights = [
  { id: 'ins-1', text: 'Highest opportunity quality in BANKING sector' },
  { id: 'ins-2', text: 'NIFTY options showing strong momentum buildup' },
  { id: 'ins-3', text: 'PCR indicates bullish sentiment across indices' },
  { id: 'ins-4', text: 'Gamma exposure increasing near 24,500 strike' },
];

export default function AiInsightsPanel() {
  return (
    <div className="section-card p-4 flex flex-col gap-3">
      {/* Header */}
      <div className="flex items-center gap-2">
        <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="var(--purple)" strokeWidth="1.8">
          <path d="M9.5 2A2.5 2.5 0 0 1 12 4.5v15a2.5 2.5 0 0 1-4.96-.46 2.5 2.5 0 0 1-2.96-3.08 3 3 0 0 1-.34-5.58 2.5 2.5 0 0 1 1.32-4.24 2.5 2.5 0 0 1 4.44-1.14Z" />
          <path d="M14.5 2A2.5 2.5 0 0 0 12 4.5v15a2.5 2.5 0 0 0 4.96-.46 2.5 2.5 0 0 0 2.96-3.08 3 3 0 0 0 .34-5.58 2.5 2.5 0 0 0-1.32-4.24 2.5 2.5 0 0 0-4.44-1.14Z" />
        </svg>
        <span className="text-xs font-700 text-foreground tracking-wide uppercase">
          AI Insights
        </span>
        <div className="live-badge ml-auto">
          <span className="pulse-dot inline-block w-[5px] h-[5px] rounded-full bg-live-green" />
          LIVE
        </div>
      </div>
      {/* Insight bullets */}
      <div className="space-y-2">
        {insights?.map((ins) => (
          <div key={ins?.id} className="flex items-start gap-2">
            <svg
              className="flex-shrink-0 mt-0.5"
              width="12"
              height="12"
              viewBox="0 0 12 12"
              fill="none"
            >
              <circle cx="6" cy="6" r="2" fill="var(--purple)" />
            </svg>
            <span className="text-xs text-foreground leading-snug">{ins?.text}</span>
          </div>
        ))}
      </div>
      {/* View all link */}
      <div className="pt-1 border-t border-border">
        <button className="text-xs text-primary font-500 hover:text-primary/80 transition-colors flex items-center gap-1">
          View All Insights
          <svg width="10" height="10" viewBox="0 0 12 12" fill="none" stroke="currentColor" strokeWidth="1.8">
            <path d="M2 6h8M6 2l4 4-4 4" strokeLinecap="round" strokeLinejoin="round" />
          </svg>
        </button>
      </div>
    </div>
  );
}
```

---

## 10. `app/components/BottomStatusBar.tsx`

```tsx
import React from 'react';
import CapitalStatusPanel from '@/app/components/CapitalStatusPanel';
import AiInsightsPanel from '@/app/components/AiInsightsPanel';
import RealTimeHealthPanel from '@/app/components/RealTimeHealthPanel';
import SessionInfoPanel from '@/app/components/SessionInfoPanel';

export default function BottomPanels() {
  return (
    <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-3">
      <CapitalStatusPanel />
      <AiInsightsPanel />
      <RealTimeHealthPanel />
      <SessionInfoPanel />
    </div>
  );
}
```

---

## 11. `app/components/CapitalProgressBar.tsx`

```tsx
'use client';

import React, { useEffect, useRef } from 'react';

type CapitalProgressBarProps = {
  value: number; // 0-100
};

export default function CapitalProgressBar({ value }: CapitalProgressBarProps) {
  const barRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (barRef.current) {
      barRef.current.style.width = `${value}%`;
    }
  }, [value]);

  return (
    <div className="w-full h-2 bg-muted rounded-full overflow-hidden">
      <div
        ref={barRef}
        className="h-full rounded-full transition-all duration-1000 ease-out"
        style={{
          width: '0%',
          background: 'linear-gradient(90deg, var(--positive) 0%, #22c55e 100%)',
        }}
      />
    </div>
  );
}
```

---

## 12. `app/components/CapitalStatus.tsx`

```tsx
import React from 'react';
import CapitalProgressBar from '@/app/components/CapitalProgressBar';

const capitalRows = [
  { id: 'cap-avail', label: 'AVAILABLE CAPITAL', value: '₹2,40,000', color: 'text-foreground' },
  { id: 'cap-alloc', label: 'ALLOCATED CAPITAL', value: '₹85,000', color: 'text-foreground' },
  { id: 'cap-reserved', label: 'RESERVED CAPITAL', value: '₹30,000', color: 'text-foreground' },
];

export default function CapitalStatusPanel() {
  return (
    <div className="section-card p-4 flex flex-col gap-3">
      {/* Header */}
      <div className="flex items-center gap-2">
        <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="var(--positive)" strokeWidth="1.8">
          <circle cx="12" cy="12" r="10" />
          <path d="M12 8v4l3 3" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
        <span className="text-xs font-700 text-foreground tracking-wide uppercase">
          Capital Status
        </span>
      </div>
      {/* Capital rows */}
      <div className="space-y-2">
        {capitalRows?.map((row) => (
          <div key={row?.id} className="flex items-center justify-between">
            <span className="text-2xs text-muted-foreground tracking-wide uppercase font-500">
              {row?.label}
            </span>
            <span className={`text-xs font-700 font-mono-nums ${row?.color}`}>
              {row?.value}
            </span>
          </div>
        ))}
      </div>
      {/* Risk Budget */}
      <div className="space-y-1.5 pt-1 border-t border-border">
        <div className="flex items-center justify-between">
          <span className="text-2xs text-muted-foreground tracking-wide uppercase font-500">
            RISK BUDGET USED
          </span>
          <span className="text-xs font-700 text-live-green font-mono-nums">18%</span>
        </div>
        <CapitalProgressBar value={18} />
      </div>
    </div>
  );
}
```

---

## 13. `app/components/DashboardHeader.tsx`

```tsx
export default function DashboardHeader() {
    return (
        <div>
            DashboardHeader
        </div>
    );
}
```

---

## 14. `app/components/KeyObjectives.tsx`

```tsx
import React from 'react';

const objectives = [
  { id: 'obj-1', text: 'Maximize risk-adjusted returns' },
  { id: 'obj-2', text: 'Preserve capital & control drawdown' },
  { id: 'obj-3', text: 'Avoid correlated exposures' },
  { id: 'obj-4', text: 'Allocate capital efficiently' },
  { id: 'obj-5', text: 'Trade only high probability setups' },
  { id: 'obj-6', text: 'Learn and improve continuously' },
];

export default function KeyObjectives() {
  return (
    <div className="px-5 py-4">
      <div className="text-2xs text-muted-foreground tracking-widest uppercase font-600 mb-4">
        Key Objectives
      </div>
      <div className="space-y-2.5">
        {objectives?.map((obj) => (
          <div key={obj?.id} className="flex items-start gap-2">
            <svg
              className="flex-shrink-0 mt-0.5"
              width="14"
              height="14"
              viewBox="0 0 16 16"
              fill="none"
            >
              <circle cx="8" cy="8" r="7" stroke="var(--positive)" strokeWidth="1.2" fill="rgba(0,212,170,0.08)" />
              <polyline
                points="4.5,8 7,10.5 11.5,5.5"
                stroke="var(--positive)"
                strokeWidth="1.6"
                strokeLinecap="round"
                strokeLinejoin="round"
              />
            </svg>
            <span className="text-xs text-foreground leading-snug">{obj?.text}</span>
          </div>
        ))}
      </div>
    </div>
  );
}
```

---

## 15. `app/components/KpiCardsRow.tsx`

```tsx
import React from 'react';
import KpiCard from '@/app/components/KpiCard';

const kpiData = [
  {
    id: 'kpi-total-opp',
    label: 'TOTAL OPPORTUNITIES',
    value: '16',
    sub: 'Active in Pool',
    iconType: 'grid' as const,
    color: 'teal' as const,
  },
  {
    id: 'kpi-tradable',
    label: 'TRADABLE',
    value: '4',
    sub: 'Ready for Allocation',
    iconType: 'target' as const,
    color: 'teal' as const,
  },
  {
    id: 'kpi-watchlist',
    label: 'WATCHLIST',
    value: '25',
    sub: 'High Quality',
    iconType: 'star' as const,
    color: 'orange' as const,
  },
  {
    id: 'kpi-confidence',
    label: 'AVG CONFIDENCE',
    value: '87.4%',
    sub: 'Across Opportunities',
    iconType: 'shield' as const,
    color: 'teal' as const,
    large: true,
  },
  {
    id: 'kpi-ev',
    label: 'AVG EV',
    value: '2.48R',
    sub: 'Expected Value',
    iconType: 'chart' as const,
    color: 'purple' as const,
  },
  {
    id: 'kpi-bias',
    label: 'MARKET BIAS',
    value: 'BULLISH',
    sub: 'Trending Regime',
    iconType: 'trend' as const,
    color: 'green' as const,
    valueLarge: true,
  },
  {
    id: 'kpi-strategies',
    label: 'ACTIVE STRATEGIES',
    value: '12',
    sub: 'Running Now',
    iconType: 'brain' as const,
    color: 'purple' as const,
  },
];

export default function KpiCardsRow() {
  return (
    <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 lg:grid-cols-7 gap-3">
      {kpiData.map((kpi) => (
        <KpiCard key={kpi.id} {...kpi} />
      ))}
    </div>
  );
}
```

---

## 16. `app/components/LeftContextPanel.tsx`

```tsx
import React from 'react';

const rows = [
  {
    id: 'ctx-mode',
    label: 'TRADING MODE',
    content: (
      <span className="flex items-center gap-2">
        <span className="live-badge text-2xs py-0.5">LIVE</span>
        <span className="text-muted-foreground text-xs font-mono">(LIVE_TRADING)</span>
      </span>
    ),
  },
  {
    id: 'ctx-obj',
    label: 'CURRENT OBJECTIVE',
    content: (
      <span className="text-primary text-xs font-500 leading-snug">
        Generate highest risk-adjusted opportunities
      </span>
    ),
  },
  {
    id: 'ctx-universe',
    label: 'UNIVERSE',
    content: (
      <span className="text-foreground text-xs leading-snug">
        Stocks · Stock Options · Index Options
      </span>
    ),
  },
  {
    id: 'ctx-regime',
    label: 'MARKET REGIME',
    content: (
      <span className="flex items-center gap-1.5">
        <span className="text-primary text-xs font-700 tracking-wide">TRENDING</span>
        <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="var(--positive)" strokeWidth="2.5">
          <polyline points="3,17 9,11 13,15 21,7" strokeLinecap="round" strokeLinejoin="round" />
          <polyline points="15,7 21,7 21,13" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
      </span>
    ),
  },
  {
    id: 'ctx-vol',
    label: 'VOLATILITY REGIME',
    content: (
      <span className="text-yellow-custom text-xs font-700 tracking-wide">NORMAL</span>
    ),
  },
  {
    id: 'ctx-risk',
    label: 'RISK APPETITE',
    content: (
      <span className="text-orange-accent text-xs font-700 tracking-wide">MODERATE</span>
    ),
  },
];

export default function LeftContextPanel() {
  return (
    <div className="px-5 py-4 space-y-3">
      {rows?.map((row) => (
        <div key={row?.id} className="flex flex-col gap-0.5">
          <span className="text-2xs text-muted-foreground tracking-widest uppercase font-600">
            {row?.label}
          </span>
          <div>{row?.content}</div>
        </div>
      ))}
    </div>
  );
}
```

---

## 17. `app/components/LiveTradingObjective-index.tsx`

```tsx
export default function LiveTradingObjectiveIndex() {
    return (
        <div>
            LiveTradingObjectiveIndex
        </div>
    );
}
```

---

## 18. `app/components/MiniSparkline.tsx`

```tsx
'use client';

import React from 'react';
import { BarChart, Bar, ResponsiveContainer, Cell } from 'recharts';

type MiniSparklineProps = {
  data: number[];
  color: string;
};

export default function MiniSparkline({ data, color }: MiniSparklineProps) {
  const chartData = data.map((v, i) => ({ v, id: `bar-${i}` }));
  const max = Math.max(...data);

  return (
    <ResponsiveContainer width="100%" height="100%">
      <BarChart data={chartData} barSize={4} barGap={1}>
        <Bar dataKey="v" radius={[1, 1, 0, 0]}>
          {chartData.map((entry, index) => (
            <Cell
              key={`cell-spark-${index}`}
              fill={color}
              fillOpacity={entry.v === max ? 1 : 0.45 + (entry.v / max) * 0.4}
            />
          ))}
        </Bar>
      </BarChart>
    </ResponsiveContainer>
  );
}
```

---

## 19. `app/components/PipelineStatus.tsx`

```tsx
export default function PipelineStatus() {
    return (
        <div>
            PipelineStatus
        </div>
    );
}
import React from 'react';

const stages = [
  {
    id: 'stage-scanner',
    label: 'SCANNER',
    status: 'Scanning',
    count: '2,841',
    unit: 'Symbols',
    icon: (
      <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.6">
        <circle cx="11" cy="11" r="8" />
        <path d="M21 21l-4.35-4.35" strokeLinecap="round" />
        <path d="M11 8v3l2 2" strokeLinecap="round" strokeLinejoin="round" />
      </svg>
    ),
    active: true,
  },
  {
    id: 'stage-prob',
    label: 'PROBABILITY',
    status: 'Evaluated',
    count: '184',
    unit: 'Candidates',
    icon: (
      <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.6">
        <path d="M10.29 3.86L1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z" />
        <line x1="12" y1="9" x2="12" y2="13" strokeLinecap="round" />
        <line x1="12" y1="17" x2="12.01" y2="17" strokeLinecap="round" />
      </svg>
    ),
    active: true,
  },
  {
    id: 'stage-brain',
    label: 'BRAIN AI',
    status: 'Approved',
    count: '28',
    unit: 'Opportunities',
    icon: (
      <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.6">
        <path d="M9.5 2A2.5 2.5 0 0 1 12 4.5v15a2.5 2.5 0 0 1-4.96-.46 2.5 2.5 0 0 1-2.96-3.08 3 3 0 0 1-.34-5.58 2.5 2.5 0 0 1 1.32-4.24 2.5 2.5 0 0 1 4.44-1.14Z" />
        <path d="M14.5 2A2.5 2.5 0 0 0 12 4.5v15a2.5 2.5 0 0 0 4.96-.46 2.5 2.5 0 0 0 2.96-3.08 3 3 0 0 0 .34-5.58 2.5 2.5 0 0 0-1.32-4.24 2.5 2.5 0 0 0-4.44-1.14Z" />
      </svg>
    ),
    active: true,
  },
  {
    id: 'stage-risk',
    label: 'RISK ENGINE',
    status: 'Approved',
    count: '12',
    unit: 'Opportunities',
    icon: (
      <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.6">
        <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z" />
        <path d="M9 12l2 2 4-4" strokeLinecap="round" strokeLinejoin="round" />
      </svg>
    ),
    active: true,
  },
  {
    id: 'stage-capital',
    label: 'CAPITAL ALLOC.',
    status: 'Allocated',
    count: '4',
    unit: 'Opportunities',
    icon: (
      <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.6">
        <circle cx="12" cy="12" r="10" />
        <path d="M12 6v6l4 2" strokeLinecap="round" strokeLinejoin="round" />
      </svg>
    ),
    active: true,
  },
  {
    id: 'stage-exec',
    label: 'EXECUTION',
    status: 'Orders',
    count: '2',
    unit: 'Pending',
    icon: (
      <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.6">
        <path d="M22 2L11 13" strokeLinecap="round" strokeLinejoin="round" />
        <path d="M22 2L15 22 11 13 2 9l20-7z" strokeLinecap="round" strokeLinejoin="round" />
      </svg>
    ),
    active: false,
    warning: true,
  },
];

export default function PipelineStatus() {
  return (
    <div className="px-4 py-4">
      <div className="text-2xs text-muted-foreground tracking-widest uppercase font-600 mb-4">
        Pipeline Status
      </div>
      {/* Stage flow — horizontal scroll on small screens */}
      <div className="flex items-start gap-1 overflow-x-auto scrollbar-thin pb-2">
        {stages?.map((stage, idx) => (
          <React.Fragment key={stage?.id}>
            <div className="flex flex-col items-center min-w-[80px] max-w-[90px]">
              {/* Circle icon */}
              <div
                className={`
                  w-12 h-12 rounded-full flex items-center justify-center border-2 relative
                  ${stage?.warning
                    ? 'border-orange-accent text-orange-accent bg-orange-accent/10' :'border-primary text-primary bg-primary/10'
                  }
                `}
              >
                {stage?.icon}
                {/* Checkmark overlay */}
                {stage?.active && !stage?.warning && (
                  <span className="absolute -bottom-1 -right-1 w-4 h-4 rounded-full bg-primary flex items-center justify-center">
                    <svg width="8" height="8" viewBox="0 0 12 12" fill="none" stroke="var(--primary-foreground)" strokeWidth="2.5">
                      <polyline points="2,6 5,9 10,3" strokeLinecap="round" strokeLinejoin="round" />
                    </svg>
                  </span>
                )}
                {stage?.warning && (
                  <span className="absolute -bottom-1 -right-1 w-4 h-4 rounded-full bg-orange-accent flex items-center justify-center">
                    <svg width="8" height="8" viewBox="0 0 12 12" fill="none" stroke="white" strokeWidth="2.5">
                      <line x1="6" y1="2" x2="6" y2="7" strokeLinecap="round" />
                      <circle cx="6" cy="9.5" r="0.5" fill="white" />
                    </svg>
                  </span>
                )}
              </div>

              {/* Label */}
              <span className={`text-2xs font-700 mt-2 text-center tracking-wide ${stage?.warning ? 'text-orange-accent' : 'text-primary'}`}>
                {stage?.label}
              </span>
              <span className="text-2xs text-muted-foreground mt-0.5 text-center">{stage?.status}</span>
              <span className={`text-sm font-700 font-mono-nums mt-1 ${stage?.warning ? 'text-orange-accent' : 'text-foreground'}`}>
                {stage?.count}
              </span>
              <span className="text-2xs text-muted-foreground text-center leading-tight">{stage?.unit}</span>
            </div>

            {/* Arrow connector */}
            {idx < stages?.length - 1 && (
              <div className="flex items-center pt-5 flex-shrink-0">
                <svg width="20" height="12" viewBox="0 0 20 12" fill="none">
                  <path d="M0 6h16M12 2l4 4-4 4" stroke="var(--primary)" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round" />
                </svg>
              </div>
            )}
          </React.Fragment>
        ))}
      </div>
    </div>
  );
}
```

---

## 20. `app/components/RealTimeHealthPanel.tsx`

```tsx
import React from 'react';

const healthItems = [
  { id: 'health-mdf', label: 'Market Data Feed', latency: '28ms' },
  { id: 'health-eb', label: 'Event Bus', latency: '12ms' },
  { id: 'health-ai', label: 'AI Models', latency: '34ms' },
  { id: 'health-broker', label: 'Broker Connection', latency: '22ms' },
];

export default function RealTimeHealthPanel() {
  return (
    <div className="section-card p-4 flex flex-col gap-3">
      {/* Header */}
      <div className="flex items-center gap-2">
        <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="var(--positive)" strokeWidth="1.8">
          <polyline points="22,12 18,12 15,21 9,3 6,12 2,12" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
        <span className="text-xs font-700 text-foreground tracking-wide uppercase">
          Real-Time Health
        </span>
      </div>
      {/* Health rows */}
      <div className="space-y-0">
        {healthItems?.map((item) => (
          <div key={item?.id} className="health-row">
            <span className="text-xs text-foreground">{item?.label}</span>
            <div className="flex items-center gap-2">
              <div className="live-badge">
                <span className="pulse-dot inline-block w-[5px] h-[5px] rounded-full bg-live-green" />
                LIVE
              </div>
              <span className="text-xs text-muted-foreground font-mono-nums w-[36px] text-right">
                {item?.latency}
              </span>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
```

---

## 21. `app/components/RuntimeHealth.tsx`

```tsx
export default function RuntimeHealth() {
    return (
        <div>
            RuntimeHealth
        </div>
    );
}
```

---

## 22. `app/components/SessionClock.tsx`

```tsx
'use client';

import React, { useState, useEffect } from 'react';

// Backend integration point: replace with WebSocket feed for real-time session data
const SESSION_CLOSE_HOUR = 15;
const SESSION_CLOSE_MIN = 30;

function padTwo(n: number): string {
  return n.toString().padStart(2, '0');
}

function formatTime(date: Date): string {
  return `${padTwo(date.getHours())}:${padTwo(date.getMinutes())}:${padTwo(date.getSeconds())}`;
}

function getTimeToClose(now: Date): string {
  const closeTime = new Date(now);
  closeTime.setHours(SESSION_CLOSE_HOUR, SESSION_CLOSE_MIN, 0, 0);
  
  let diff = closeTime.getTime() - now.getTime();
  if (diff < 0) diff = 0;
  
  const h = Math.floor(diff / 3600000);
  const m = Math.floor((diff % 3600000) / 60000);
  const s = Math.floor((diff % 60000) / 1000);
  
  return `${padTwo(h)}:${padTwo(m)}:${padTwo(s)}`;
}

export default function SessionClock() {
  const [sessionTime, setSessionTime] = useState('--:--:--');
  const [timeToClose, setTimeToClose] = useState('--:--:--');
  const [lastUpdated, setLastUpdated] = useState('--:--:--');

  useEffect(() => {
    const tick = () => {
      const now = new Date();
      setSessionTime(formatTime(now));
      setTimeToClose(getTimeToClose(now));
      setLastUpdated(formatTime(now));
    };
    tick();
    const id = setInterval(tick, 1000);
    return () => clearInterval(id);
  }, []);

  const rows = [
    { id: 'sess-time', label: 'SESSION TIME', value: sessionTime },
    { id: 'sess-close', label: 'TIME TO CLOSE', value: timeToClose },
    { id: 'sess-updated', label: 'LAST UPDATED', value: lastUpdated },
  ];

  return (
    <div className="space-y-2 border-t border-border pt-2">
      {rows.map((row) => (
        <div key={row.id} className="flex items-center justify-between">
          <span className="text-2xs text-muted-foreground tracking-wide uppercase font-500">
            {row.label}
          </span>
          <span className="text-xs font-700 font-mono-nums text-foreground">{row.value}</span>
        </div>
      ))}
    </div>
  );
}
```

---

## 23. `app/components/SessionInfo.tsx`

```tsx
export default function SessionInfo() {
    return (
        <div>
            SessionInfo
        </div>
    );
}
```

---

## 24. `app/components/SessionInfoPanel.tsx`

```tsx
import React from 'react';
import SessionClock from '@/app/components/SessionClock';

const staticRows = [
  { id: 'sess-status', label: 'MARKET STATUS', value: 'OPEN', valueClass: 'text-live-green font-700' },
];

export default function SessionInfoPanel() {
  return (
    <div className="section-card p-4 flex flex-col gap-3">
      {/* Header */}
      <div className="flex items-center gap-2">
        <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="var(--warning)" strokeWidth="1.8">
          <circle cx="12" cy="12" r="10" />
          <polyline points="12,6 12,12 16,14" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
        <span className="text-xs font-700 text-foreground tracking-wide uppercase">
          Session Info
        </span>
      </div>
      {/* Static rows */}
      <div className="space-y-2">
        {staticRows?.map((row) => (
          <div key={row?.id} className="flex items-center justify-between">
            <span className="text-2xs text-muted-foreground tracking-wide uppercase font-500">
              {row?.label}
            </span>
            <span className={`text-xs font-mono-nums ${row?.valueClass}`}>{row?.value}</span>
          </div>
        ))}
      </div>
      {/* Dynamic clock rows */}
      <SessionClock />
    </div>
  );
}
```

---

## 25. `app/components/StatsRow.tsx`

```tsx
import React from 'react';
import MiniSparkline from '@/app/components/MiniSparkline';

const statsData = [
  {
    id: 'stat-scanned',
    label: 'SYMBOLS SCANNED',
    sublabel: '(30M)',
    value: '2,841',
    color: 'teal' as const,
    sparkData: [18, 22, 19, 28, 24, 31, 27, 35, 29, 38],
  },
  {
    id: 'stat-candidates',
    label: 'CANDIDATES FOUND',
    sublabel: '(30M)',
    value: '184',
    color: 'purple' as const,
    sparkData: [12, 8, 15, 11, 18, 14, 20, 16, 22, 18],
  },
  {
    id: 'stat-evaluated',
    label: 'AI EVALUATED',
    sublabel: '(30M)',
    value: '184',
    color: 'purple' as const,
    sparkData: [10, 14, 12, 17, 13, 19, 15, 21, 17, 20],
  },
  {
    id: 'stat-pool',
    label: 'OPPORTUNITIES IN POOL',
    sublabel: '',
    value: '16',
    color: 'orange' as const,
    sparkData: [6, 9, 7, 12, 8, 14, 10, 16, 13, 16],
  },
  {
    id: 'stat-tradable',
    label: 'TRADABLE',
    sublabel: '(OPPORTUNITIES)',
    value: '4',
    color: 'teal' as const,
    sparkData: [2, 3, 2, 4, 3, 5, 3, 4, 3, 4],
  },
  {
    id: 'stat-orders',
    label: 'ORDERS PENDING',
    sublabel: '',
    value: '2',
    color: 'orange' as const,
    sparkData: [1, 2, 1, 3, 2, 4, 2, 3, 2, 2],
  },
  {
    id: 'stat-positions',
    label: 'OPEN POSITIONS',
    sublabel: '',
    value: '2',
    color: 'purple' as const,
    sparkData: [1, 1, 2, 1, 2, 2, 3, 2, 2, 2],
  },
];

const colorMap = {
  teal: '#00d4aa',
  purple: '#8b5cf6',
  orange: '#f97316',
};

export default function StatsRow() {
  return (
    <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 lg:grid-cols-7 gap-3">
      {statsData.map((stat) => (
        <div key={stat.id} className="stat-mini-card flex flex-col gap-1">
          <div className="flex flex-col gap-0">
            <span className="text-2xs text-muted-foreground tracking-widest uppercase font-600 leading-tight">
              {stat.label}
            </span>
            {stat.sublabel && (
              <span className="text-2xs text-muted-foreground leading-tight">{stat.sublabel}</span>
            )}
          </div>
          <div className="flex items-end justify-between mt-1 gap-2">
            <span className="font-mono-nums font-700 text-2xl text-foreground">
              {stat.value}
            </span>
            <div className="flex-shrink-0 w-[60px] h-[28px]">
              <MiniSparkline data={stat.sparkData} color={colorMap[stat.color]} />
            </div>
          </div>
        </div>
      ))}
    </div>
  );
}
```

---

## 26. `app/components/TradingObjectiveSection.tsx`

```tsx
import React from 'react';
import LeftContextPanel from '@/app/components/LeftContextPanel';
import PipelineStatus from '@/app/components/PipelineStatus';
import KeyObjectives from '@/app/components/KeyObjectives';

export default function TradingObjectiveSection() {
  return (
    <div className="section-card overflow-hidden">
      {/* Section Header */}
      <div className="flex items-center gap-3 px-5 py-3 border-b border-border">
        <div className="flex items-center gap-2">
          <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="var(--primary)" strokeWidth="1.8">
            <circle cx="12" cy="12" r="3" />
            <path d="M12 2v3M12 19v3M2 12h3M19 12h3" strokeLinecap="round" />
            <path d="M4.93 4.93l2.12 2.12M16.95 16.95l2.12 2.12M4.93 19.07l2.12-2.12M16.95 7.05l2.12-2.12" strokeLinecap="round" />
          </svg>
          <span className="text-sm font-700 text-foreground tracking-wide uppercase">
            Live AI Trading Objective
          </span>
        </div>
        <div className="live-badge">
          <span className="pulse-dot inline-block w-[6px] h-[6px] rounded-full bg-live-green" />
          LIVE
        </div>
      </div>

      {/* Three-panel body */}
      <div className="grid grid-cols-1 lg:grid-cols-[280px_1fr_260px] xl:grid-cols-[300px_1fr_280px] divide-y lg:divide-y-0 lg:divide-x divide-border">
        <LeftContextPanel />
        <PipelineStatus />
        <KeyObjectives />
      </div>
    </div>
  );
}
```

---

## 27. `hooks/useDashboard.ts`

```ts
import type { DashboardSummary, DashboardState } from '../types/dashboard.types';

const defaultSummary: DashboardSummary = {
  totalOpportunities: 0,
  tradable: 0,
  watchlist: 0,
  averageConfidence: 0,
  averageEV: 0,
  marketBias: 'Neutral',
  activeStrategies: 0,
};

export function useDashboard(): DashboardState {
  return {
    summary: defaultSummary,
    loading: false,
    error: null,
  };
}
```

---

## 28. `providers/DashboardProvider.tsx`

```tsx
export function DashboardProvider({ children }: { children: React.ReactNode }) {
    return children;
}
```

---

## 29. `services/dashboard.service.ts`

```ts
export class DashboardService {}
```

---

## 30. `types/dashboard.types.ts`

```ts
export interface DashboardSummary {
  totalOpportunities: number;
  tradable: number;
  watchlist: number;
  averageConfidence: number;
  averageEV: number;
  marketBias: string;
  activeStrategies: number;
}

export interface DashboardState {
  summary: DashboardSummary;
  loading: boolean;
  error: Error | null;
}
```

---

## 31. `styles/dashboard.css`

```css
/* Dashboard placeholder styles */
/* =======================================================
   Dashboard Theme Variables
   TODO: Move to global theme.css in production
======================================================= */
:root {
  /* Backgrounds */
  --card-bg: #131c2e;
  --card-bg-hover: #18233b;
  --page-bg: #0f172a;

  /* Borders */
  --border-color: #22314d;
  --border-hover: #3a5070;

  /* Text */
  --text-primary: #ffffff;
  --text-secondary: #94a3b8;
  --text-muted: #64748b;

  /* Accent colors (used by SummaryCard) */
  --accent-green: #22c55e;
  --accent-orange: #f59e0b;
  --accent-blue: #3b82f6;
  --accent-purple: #a855f7;
  --accent-neon-green: #4ade80;

  /* Status */
  --danger: #ff4d4d;
  --danger-light: #ff6b6b;

  /* Skeleton */
  --skeleton-base: #18233b;
  --skeleton-highlight: #24344f;

  /* Spacing system (8‑point) */
  --spacing-1: 4px;
  --spacing-2: 8px;
  --spacing-3: 12px;
  --spacing-4: 16px;
  --spacing-6: 24px;
  --spacing-8: 32px;
  --spacing-12: 48px;
  --spacing-16: 64px;

  /* Radius */
  --radius-lg: 14px;

  /* Transitions */
  --transition: 0.18s ease;
}

/* =======================================================
   Reduced Motion
======================================================= */
@media (prefers-reduced-motion: reduce) {
  * {
    animation-duration: 0.01ms !important;
    animation-iteration-count: 1 !important;
    transition-duration: 0.01ms !important;
  }
}

/* =======================================================
   Dashboard Layout
======================================================= */
.dashboard-container {
  background-color: var(--page-bg);
  padding: var(--spacing-6);
  min-height: 100vh;
  max-width: 1900px;
  margin: 0 auto;
  color: var(--text-primary);
  font-family: system-ui, -apple-system, 'Segoe UI', Roboto, sans-serif;
}

/* =======================================================
   Top Summary Cards
======================================================= */
.top-summary-cards {
  width: 100%;
  margin-bottom: var(--spacing-6);
}

.summary-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
  gap: var(--spacing-4);
}

.summary-grid.loading {
  opacity: 0.85;
}

/* Force 7 columns on large screens */
@media (min-width: 1280px) {
  .summary-grid {
    grid-template-columns: repeat(7, 1fr);
  }
}

/* =======================================================
   SummaryCard base styles (applied to the card container)
======================================================= */
.summary-card {
  background: var(--card-bg);
  border: 1px solid var(--border-color);
  border-radius: var(--radius-lg);
  padding: var(--spacing-4);
  min-height: 104px;
  display: flex;
  align-items: center;
  gap: var(--spacing-3);
  transition:
    background var(--transition),
    border-color var(--transition),
    transform var(--transition),
    box-shadow var(--transition);
  animation: fadeIn 0.18s ease;
  cursor: default;
}

.summary-card:hover {
  background: var(--card-bg-hover);
  border-color: var(--border-hover);
  transform: translateY(-1px);
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.22);
}

.summary-card:focus-visible {
  outline: 2px solid var(--accent-blue);
  outline-offset: 2px;
}

@keyframes fadeIn {
  from {
    opacity: 0;
    transform: translateY(8px);
  }
  to {
    opacity: 1;
    transform: none;
  }
}

/* =======================================================
   Skeleton (shimmer effect)
======================================================= */
.summary-card.skeleton {
  pointer-events: none;
  user-select: none;
  background: linear-gradient(
    90deg,
    var(--skeleton-base) 0%,
    var(--skeleton-highlight) 50%,
    var(--skeleton-base) 100%
  );
  background-size: 200% 100%;
  animation: shimmer 1.3s infinite;
}

@keyframes shimmer {
  0% {
    background-position: -200% 0;
  }
  100% {
    background-position: 200% 0;
  }
}

.skeleton-icon {
  width: 36px;
  height: 36px;
  border-radius: 50%;
  background: var(--skeleton-highlight);
  flex-shrink: 0;
}

.skeleton-content {
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: var(--spacing-2);
}

.skeleton-title {
  height: 12px;
  width: 60%;
  background: var(--skeleton-highlight);
  border-radius: 4px;
}

.skeleton-value {
  height: 24px;
  width: 40%;
  background: var(--skeleton-highlight);
  border-radius: 4px;
}

.skeleton-subtitle {
  height: 12px;
  width: 70%;
  background: var(--skeleton-highlight);
  border-radius: 4px;
}

/* =======================================================
   Error state
======================================================= */
.summary-card.error {
  background: var(--card-bg);
  border-color: var(--danger);
  display: flex;
  align-items: center;
  gap: var(--spacing-3);
  color: var(--text-secondary);
}

.error-icon {
  font-size: 24px;
  color: var(--danger);
  flex-shrink: 0;
}

.error-content {
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.error-message {
  font-size: 13px;
  font-weight: 500;
  color: var(--text-primary);
}

.error-retry {
  font-size: 11px;
  color: var(--text-muted);
  animation: pulse-text 1.5s ease-in-out infinite;
}

@keyframes pulse-text {
  0%, 100% { opacity: 1; }
  50% { opacity: 0.5; }
}

/* =======================================================
   Responsive fine-tuning for very small screens
======================================================= */
@media (max-width: 480px) {
  .summary-grid {
    grid-template-columns: repeat(2, 1fr);
    gap: var(--spacing-2);
  }
  .summary-card {
    min-height: 80px;
    padding: var(--spacing-2);
  }
}

/* =======================================================
   Future sections (placeholders)
======================================================= */

/* Live Trading Objective */
/* .trading-objective { ... } */

/* AI Decision Pipeline */
/* .pipeline { ... } */

/* Capital Allocation */
/* .capital-status { ... } */

/* Active Opportunity Pool */
/* .opportunity-pool { ... } */

/* Opportunity Table */
/* .opportunity-table { ... } */

/* Opportunity Details Drawer */
/* .opportunity-drawer { ... } */

/* Bottom Status Bar */
/* .status-bar { ... } */
```

---

## Excluded Binary Assets

The following files are binary images and cannot be dumped as text source:

- `assets/images/app_logo.png.png`
- `assets/images/no_image.png`
