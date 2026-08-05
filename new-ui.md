/app/frontend/vite.config.ts


import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig({
  plugins: [react()],
  server: {
    host: '0.0.0.0',
    port: 3000,
    strictPort: true,
    allowedHosts: true,
    hmr: { clientPort: 443, protocol: 'wss' },
    watch: { usePolling: true },
  },
  preview: { host: '0.0.0.0', port: 3000 },
})


------------------------------------------------------------------------------------------------

/app/frontend/index.html



<!doctype html>
<html lang="en">
  <head>
    <meta charset="UTF-8" />
    <link rel="icon" type="image/svg+xml" href="/favicon.svg" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <meta name="theme-color" content="#070b12" />
    <title>Romala AI · Trading Dashboard</title>
  </head>
  <body>
    <div id="root"></div>
    <script type="module" src="/src/main.tsx"></script>
  </body>
</html>

-----------------------------------------------------------------------------------------------------
/app/frontend/tsconfig.json

{
  "compilerOptions": {
    "target": "ES2021",
    "useDefineForClassFields": true,
    "lib": ["ES2021", "DOM", "DOM.Iterable"],
    "module": "ESNext",
    "skipLibCheck": true,
    "moduleResolution": "bundler",
    "allowImportingTsExtensions": true,
    "resolveJsonModule": true,
    "isolatedModules": true,
    "noEmit": true,
    "jsx": "react-jsx",
    "strict": true,
    "noUnusedLocals": false,
    "noUnusedParameters": false,
    "noFallthroughCasesInSwitch": true,
    "forceConsistentCasingInFileNames": true
  },
  "include": ["src"],
  "references": [{ "path": "./tsconfig.node.json" }]
}


------------------------------------------------------------------------------------------------

/app/frontend/public/favicon.svg

<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32"><rect width="32" height="32" rx="7" fill="#0a0e17"/><path d="M6 22 L12 12 L17 18 L26 8" fill="none" stroke="#22d3ee" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"/><circle cx="26" cy="8" r="2.6" fill="#22c55e"/></svg>

------------------------------------------------------------------------------------------------------------------

/app/frontend/src/vite-env.d.ts

/// <reference types="vite/client" />

--------------------------------------------------------------------------------------------------------

/app/frontend/tsconfig.node.json

{
  "compilerOptions": {
    "composite": true,
    "skipLibCheck": true,
    "module": "ESNext",
    "moduleResolution": "bundler",
    "allowSyntheticDefaultImports": true,
    "strict": true
  },
  "include": ["vite.config.ts"]
}


--------------------------------------------------------------------------------------------------------

/app/frontend/src/main.tsx

import React from 'react'
import { createRoot } from 'react-dom/client'
import DashboardLayout from './Dashboard/app/layout'
import DashboardPage from './Dashboard/app/page'
import './Dashboard/styles/dashboard.css'

createRoot(document.getElementById('root') as HTMLElement).render(
  <React.StrictMode>
    <DashboardLayout>
      <DashboardPage />
    </DashboardLayout>
  </React.StrictMode>,
)


---------------------------------------------------------------------------------------------------

/app/frontend/src/Dashboard/types/dashboard.types.ts

// Dashboard domain types — Phase 1 (UI only, mock data)

export type TradingMode = 'LIVE' | 'PAPER' | 'SIMULATION'
export type Regime = 'TRENDING' | 'RANGING' | 'VOLATILE' | 'NORMAL'
export type Bias = 'BULLISH' | 'BEARISH' | 'NEUTRAL'
export type Level = 'LOW' | 'MODERATE' | 'HIGH'
export type Direction = 'BUY' | 'SELL'
export type AssetType = 'STOCK' | 'STOCK OPTION' | 'INDEX OPTION' | 'FUTURE' | 'ETF'
export type OppStatus = 'ALLOCATED' | 'RISK APPROVED' | 'WAITING CAPITAL' | 'WATCHLIST'
export type HealthState = 'LIVE' | 'DEGRADED' | 'DOWN'
export type Tone = 'positive' | 'warning' | 'danger' | 'primary' | 'accent' | 'muted'

export interface KpiCardData {
  id: string
  label: string
  value: string
  sub: string
  icon: string
  tone: Tone
}

export interface ContextRow {
  label: string
  value: string
  tone?: Tone
  badge?: boolean
}

export interface PipelineStage {
  id: string
  title: string
  icon: string
  action: string
  count: string
  unit: string
  tone: Tone
  done: boolean
}

export interface StatCardData {
  id: string
  label: string
  window: string
  value: string
  tone: Tone
  spark: number[]
}

export interface CapitalStatusData {
  available: number
  allocated: number
  reserved: number
  riskBudgetUsedPct: number
}

export interface HealthChannel {
  id: string
  label: string
  state: HealthState
  latencyMs: number
}

export interface SessionData {
  marketStatus: 'OPEN' | 'CLOSED' | 'PRE-OPEN'
  sessionTime: string
  timeToClose: string
  lastUpdated: string
}

export interface AiInsight {
  id: string
  text: string
  tone: Tone
}

export interface Opportunity {
  id: string
  rank: number
  rankDelta: number
  symbol: string
  exchange: string
  starred: boolean
  assetType: AssetType
  direction: Direction
  strategy: string
  strategyKind: string
  score: number
  probability: number
  probabilityLabel: string
  ev: number
  capitalReq: number
  qty: number
  status: OppStatus
  updated: string
  updatedAgo: string
}

export interface OppSummaryCard {
  id: string
  label: string
  value: string
  sub: string
  icon: string
  tone: Tone
}

export interface ScoreFactor {
  label: string
  value: number
}

export interface MarketContext {
  regime: string
  volatility: string
  volume: string
  breadth: string
  sentiment: string
}

export interface KeyLevel {
  label: string
  value: number
  tone: Tone
}

export interface OpportunityDetail {
  symbol: string
  exchange: string
  assetType: AssetType
  direction: Direction
  score: number
  factors: ScoreFactor[]
  overall: number
  context: MarketContext
  candles: { o: number; h: number; l: number; c: number }[]
  levels: KeyLevel[]
}

export interface DashboardData {
  kpis: KpiCardData[]
  context: ContextRow[]
  pipeline: PipelineStage[]
  objectives: string[]
  stats: StatCardData[]
  capital: CapitalStatusData
  health: HealthChannel[]
  session: SessionData
  insights: AiInsight[]
  pool: {
    summary: OppSummaryCard[]
    universeCoveragePct: number
    universeScanned: number
    universeTotal: number
    opportunities: Opportunity[]
    selectedDetail: OpportunityDetail
  }
}


------------------------------------------------------------------------------------------------
/app/frontend/src/Dashboard/services/dashboard.service.ts

import type { DashboardData } from '../types/dashboard.types'

// Mock service layer — Phase 1. No fetch/axios/API. Returns static snapshot.
const spark = (seed: number, n = 16): number[] =>
  Array.from({ length: n }, (_, i) => {
    const x = Math.sin(seed + i * 0.9) * 0.5 + Math.sin(seed * 1.7 + i * 0.4) * 0.5
    return Math.round((x * 0.5 + 0.5) * 90 + 10)
  })

const MOCK: DashboardData = {
  kpis: [
    { id: 'total', label: 'Total Opportunities', value: '16', sub: 'Active in Pool', icon: 'layers', tone: 'positive' },
    { id: 'tradable', label: 'Tradable', value: '4', sub: 'Ready for Allocation', icon: 'target', tone: 'positive' },
    { id: 'watchlist', label: 'Watchlist', value: '25', sub: 'High Quality', icon: 'star', tone: 'warning' },
    { id: 'confidence', label: 'Avg Confidence', value: '87.4%', sub: 'Across Opportunities', icon: 'shield-check', tone: 'primary' },
    { id: 'ev', label: 'Avg EV', value: '2.48R', sub: 'Expected Value', icon: 'bar-chart-3', tone: 'accent' },
    { id: 'bias', label: 'Market Bias', value: 'BULLISH', sub: 'Trending Regime', icon: 'trending-up', tone: 'positive' },
    { id: 'strategies', label: 'Active Strategies', value: '12', sub: 'Running Now', icon: 'brain', tone: 'primary' },
  ],
  context: [
    { label: 'Trading Mode', value: 'LIVE  (LIVE_TRADING)', tone: 'positive', badge: true },
    { label: 'Current Objective', value: 'Generate highest risk-adjusted opportunities', tone: 'positive' },
    { label: 'Universe', value: 'Stocks · Stock Options · Index Options' },
    { label: 'Market Regime', value: 'TRENDING', tone: 'positive' },
    { label: 'Volatility Regime', value: 'NORMAL', tone: 'warning' },
    { label: 'Risk Appetite', value: 'MODERATE', tone: 'warning' },
  ],
  pipeline: [
    { id: 'scanner', title: 'SCANNER', icon: 'radar', action: 'Scanning', count: '2,841', unit: 'Symbols', tone: 'positive', done: true },
    { id: 'probability', title: 'PROBABILITY', icon: 'activity', action: 'Evaluated', count: '184', unit: 'Candidates', tone: 'primary', done: true },
    { id: 'brain', title: 'BRAIN AI', icon: 'brain', action: 'Approved', count: '28', unit: 'Opportunities', tone: 'primary', done: true },
    { id: 'risk', title: 'RISK ENGINE', icon: 'shield-check', action: 'Approved', count: '12', unit: 'Opportunities', tone: 'positive', done: true },
    { id: 'capital', title: 'CAPITAL ALLOC', icon: 'pie-chart', action: 'Allocated', count: '4', unit: 'Opportunities', tone: 'accent', done: true },
    { id: 'execution', title: 'EXECUTION', icon: 'rocket', action: 'Orders', count: '2', unit: 'Pending', tone: 'warning', done: false },
  ],
  objectives: [
    'Maximize risk-adjusted returns',
    'Preserve capital & control drawdown',
    'Avoid correlated exposures',
    'Allocate capital efficiently',
    'Trade only high probability setups',
    'Learn and improve continuously',
  ],
  stats: [
    { id: 's1', label: 'Symbols Scanned', window: '30M', value: '2,841', tone: 'positive', spark: spark(1) },
    { id: 's2', label: 'Candidates Found', window: '30M', value: '184', tone: 'primary', spark: spark(4) },
    { id: 's3', label: 'AI Evaluated', window: '30M', value: '184', tone: 'accent', spark: spark(7) },
    { id: 's4', label: 'Opportunities in Pool', window: '', value: '16', tone: 'warning', spark: spark(10) },
    { id: 's5', label: 'Tradable (Opportunities)', window: '', value: '4', tone: 'positive', spark: spark(13) },
    { id: 's6', label: 'Orders Pending', window: '', value: '2', tone: 'danger', spark: spark(16) },
    { id: 's7', label: 'Open Positions', window: '', value: '2', tone: 'accent', spark: spark(19) },
  ],
  capital: { available: 240000, allocated: 85000, reserved: 30000, riskBudgetUsedPct: 18 },
  health: [
    { id: 'feed', label: 'Market Data Feed', state: 'LIVE', latencyMs: 28 },
    { id: 'bus', label: 'Event Bus', state: 'LIVE', latencyMs: 12 },
    { id: 'ai', label: 'AI Models', state: 'LIVE', latencyMs: 34 },
    { id: 'broker', label: 'Broker Connection', state: 'LIVE', latencyMs: 22 },
  ],
  session: { marketStatus: 'OPEN', sessionTime: '22:23:59', timeToClose: '03:06:01', lastUpdated: '22:23:59' },
  insights: [
    { id: 'i1', text: 'Highest opportunity quality in BANKING sector', tone: 'positive' },
    { id: 'i2', text: 'NIFTY options showing strong momentum', tone: 'primary' },
    { id: 'i3', text: 'PCR indicates bullish sentiment', tone: 'accent' },
    { id: 'i4', text: 'Gamma exposure increasing', tone: 'warning' },
  ],
  pool: {
    summary: [
      { id: 'p1', label: 'Total Opportunities', value: '16', sub: 'In Pool', icon: 'layers', tone: 'primary' },
      { id: 'p2', label: 'Tradable', value: '7', sub: 'Risk Approved', icon: 'shield-check', tone: 'positive' },
      { id: 'p3', label: 'Allocated', value: '4', sub: 'Capital Reserved', icon: 'pie-chart', tone: 'accent' },
      { id: 'p4', label: 'Orders Pending', value: '2', sub: 'Awaiting Execution', icon: 'clock', tone: 'warning' },
      { id: 'p5', label: 'Scanners Active', value: '8', sub: 'Running', icon: 'radar', tone: 'primary' },
    ],
    universeCoveragePct: 78,
    universeScanned: 2148,
    universeTotal: 2750,
    opportunities: [
      { id: 'o1', rank: 1, rankDelta: 2, symbol: 'RELIANCE', exchange: 'NSE', starred: true, assetType: 'STOCK', direction: 'BUY', strategy: 'EMA + RSI', strategyKind: 'Momentum', score: 97, probability: 94, probabilityLabel: 'High', ev: 3.42, capitalReq: 30000, qty: 15, status: 'ALLOCATED', updated: '09:24:15', updatedAgo: '2s ago' },
      { id: 'o2', rank: 2, rankDelta: 0, symbol: 'NIFTY 25 MAY 25000 CE', exchange: 'NFO', starred: true, assetType: 'INDEX OPTION', direction: 'BUY', strategy: 'PCR + Breakout', strategyKind: 'Options Flow', score: 96, probability: 93, probabilityLabel: 'Very High', ev: 5.12, capitalReq: 25000, qty: 50, status: 'RISK APPROVED', updated: '09:24:10', updatedAgo: '7s ago' },
      { id: 'o3', rank: 3, rankDelta: 1, symbol: 'INFY', exchange: 'NSE', starred: false, assetType: 'STOCK', direction: 'BUY', strategy: 'Breakout + Vol', strategyKind: 'Momentum', score: 90, probability: 88, probabilityLabel: 'High', ev: 2.81, capitalReq: 20000, qty: 25, status: 'WAITING CAPITAL', updated: '09:23:58', updatedAgo: '19s ago' },
      { id: 'o4', rank: 4, rankDelta: 0, symbol: 'BANKNIFTY 25 MAY 49000 PE', exchange: 'NFO', starred: true, assetType: 'INDEX OPTION', direction: 'SELL', strategy: 'Gamma + OI', strategyKind: 'Options Flow', score: 88, probability: 86, probabilityLabel: 'High', ev: 3.01, capitalReq: 18000, qty: 40, status: 'RISK APPROVED', updated: '09:23:41', updatedAgo: '36s ago' },
      { id: 'o5', rank: 5, rankDelta: 3, symbol: 'TCS', exchange: 'NSE', starred: false, assetType: 'STOCK', direction: 'BUY', strategy: 'Trend Following', strategyKind: 'Momentum', score: 83, probability: 83, probabilityLabel: 'Med', ev: 2.21, capitalReq: 15000, qty: 10, status: 'WAITING CAPITAL', updated: '09:23:32', updatedAgo: '45s ago' },
      { id: 'o6', rank: 6, rankDelta: -1, symbol: 'HDFCBANK', exchange: 'NSE', starred: false, assetType: 'STOCK', direction: 'SELL', strategy: 'Reversal + RSI', strategyKind: 'Reversal', score: 79, probability: 78, probabilityLabel: 'Med', ev: 1.91, capitalReq: 12000, qty: 8, status: 'WATCHLIST', updated: '09:23:15', updatedAgo: '1m ago' },
      { id: 'o7', rank: 7, rankDelta: 0, symbol: 'NIFTY 25 MAY 24800 PE', exchange: 'NFO', starred: true, assetType: 'INDEX OPTION', direction: 'BUY', strategy: 'Support + PCR', strategyKind: 'Options Flow', score: 76, probability: 76, probabilityLabel: 'Med', ev: 1.72, capitalReq: 10000, qty: 30, status: 'WATCHLIST', updated: '09:23:02', updatedAgo: '1m ago' },
      { id: 'o8', rank: 8, rankDelta: 1, symbol: 'LT', exchange: 'NSE', starred: false, assetType: 'STOCK', direction: 'BUY', strategy: 'Breakout', strategyKind: 'Momentum', score: 72, probability: 72, probabilityLabel: 'Med', ev: 1.63, capitalReq: 10000, qty: 12, status: 'WATCHLIST', updated: '09:22:55', updatedAgo: '1m ago' },
    ],
    selectedDetail: {
      symbol: 'RELIANCE',
      exchange: 'NSE',
      assetType: 'STOCK',
      direction: 'BUY',
      score: 97,
      factors: [
        { label: 'Probability', value: 94 },
        { label: 'Brain Score', value: 91 },
        { label: 'Liquidity', value: 96 },
        { label: 'Trend Strength', value: 93 },
        { label: 'Risk Reward', value: 92 },
      ],
      overall: 97,
      context: { regime: 'TRENDING', volatility: 'NORMAL', volume: 'HIGH', breadth: 'POSITIVE', sentiment: 'BULLISH' },
      candles: [
        { o: 2895, h: 2908, l: 2890, c: 2902 }, { o: 2902, h: 2915, l: 2899, c: 2911 },
        { o: 2911, h: 2919, l: 2905, c: 2908 }, { o: 2908, h: 2913, l: 2896, c: 2900 },
        { o: 2900, h: 2924, l: 2898, c: 2921 }, { o: 2921, h: 2932, l: 2918, c: 2929 },
        { o: 2929, h: 2938, l: 2924, c: 2926 }, { o: 2926, h: 2934, l: 2915, c: 2919 },
        { o: 2919, h: 2941, l: 2917, c: 2938 }, { o: 2938, h: 2952, l: 2935, c: 2949 },
        { o: 2949, h: 2958, l: 2944, c: 2946 }, { o: 2946, h: 2955, l: 2939, c: 2953 },
      ],
      levels: [
        { label: 'Support', value: 2915, tone: 'positive' },
        { label: 'Resistance', value: 2975, tone: 'danger' },
        { label: 'Stop Loss', value: 2895, tone: 'warning' },
        { label: 'Target 1', value: 2955, tone: 'positive' },
        { label: 'Target 2', value: 2985, tone: 'positive' },
      ],
    },
  },
}

export const dashboardService = {
  getSnapshot(): DashboardData {
    return MOCK
  },
}

-----------------------------------------------------------------------------------------------------

/app/frontend/src/Dashboard/hooks/useDashboard.ts

import { useMemo, useState, useCallback } from 'react'
import { dashboardService } from '../services/dashboard.service'
import type { DashboardData } from '../types/dashboard.types'

export interface UseDashboard {
  data: DashboardData
  selectedOpportunityId: string
  selectOpportunity: (id: string) => void
  assetFilter: string
  setAssetFilter: (a: string) => void
  isLive: boolean
}

// Phase 1 mock hook. UI state only, static data source.
export function useDashboard(): UseDashboard {
  const data = useMemo(() => dashboardService.getSnapshot(), [])
  const [selectedOpportunityId, setSelected] = useState<string>(data.pool.opportunities[0]?.id ?? '')
  const [assetFilter, setAssetFilter] = useState<string>('All')

  const selectOpportunity = useCallback((id: string) => setSelected(id), [])

  return {
    data,
    selectedOpportunityId,
    selectOpportunity,
    assetFilter,
    setAssetFilter,
    isLive: true,
  }
}


------------------------------------------------------------------------------------------------------

Dashboard/providers/DashboardProvider.tsx

import React, { createContext, useContext } from 'react'
import { useDashboard, type UseDashboard } from '../hooks/useDashboard'

const DashboardContext = createContext<UseDashboard | null>(null)

export const DashboardProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const value = useDashboard()
  return <DashboardContext.Provider value={value}>{children}</DashboardContext.Provider>
}

export function useDashboardContext(): UseDashboard {
  const ctx = useContext(DashboardContext)
  if (!ctx) throw new Error('useDashboardContext must be used within DashboardProvider')
  return ctx
}


---------------------------------------------------------------------------------------------------------

Dashboard/components/Icon.tsx

import React from 'react'
import {
  Layers, Target, Star, ShieldCheck, BarChart3, TrendingUp, Brain, Radar,
  Activity, PieChart, Rocket, Clock, Search, SlidersHorizontal, Columns3,
  Maximize2, X, ChevronRight, ChevronLeft, ChevronsLeft, ChevronsRight,
  ChevronDown, DollarSign, Sparkles, HeartPulse, CalendarClock, Check,
  ArrowRight, ArrowUp, ArrowDown, Zap, Circle, type LucideProps,
} from 'lucide-react'

const MAP: Record<string, React.ComponentType<LucideProps>> = {
  layers: Layers, target: Target, star: Star, 'shield-check': ShieldCheck,
  'bar-chart-3': BarChart3, 'trending-up': TrendingUp, brain: Brain, radar: Radar,
  activity: Activity, 'pie-chart': PieChart, rocket: Rocket, clock: Clock,
  search: Search, filter: SlidersHorizontal, columns: Columns3, maximize: Maximize2,
  x: X, 'chevron-right': ChevronRight, 'chevron-left': ChevronLeft,
  'chevrons-left': ChevronsLeft, 'chevrons-right': ChevronsRight, 'chevron-down': ChevronDown,
  'dollar-sign': DollarSign, sparkles: Sparkles, 'heart-pulse': HeartPulse,
  'calendar-clock': CalendarClock, check: Check, 'arrow-right': ArrowRight,
  'arrow-up': ArrowUp, 'arrow-down': ArrowDown, zap: Zap, circle: Circle,
}

interface IconProps extends LucideProps {
  name: string
}

export const Icon: React.FC<IconProps> = ({ name, ...rest }) => {
  const Cmp = MAP[name] ?? Circle
  return <Cmp {...rest} />
}


-------------------------------------------------------------------------------------------------------

Dashboard/components/format.ts

// INR + number formatting helpers (Phase 1)
export const inr = (n: number): string =>
  '₹' + n.toLocaleString('en-IN', { maximumFractionDigits: 0 })

export const compactInr = (n: number): string => inr(n)


---------------------------------------------------------------------------------------------------

Dashboard/components/ScoreRing.tsx

import React, { memo } from 'react'
import type { Tone } from '../types/dashboard.types'

interface ScoreRingProps {
  value: number
  size?: number
  stroke?: number
  tone?: Tone
  label?: string
}

// Lightweight SVG progress ring (no chart lib).
export const ScoreRing: React.FC<ScoreRingProps> = memo(
  ({ value, size = 40, stroke = 4, tone = 'positive', label }) => {
    const r = (size - stroke) / 2
    const c = 2 * Math.PI * r
    const dash = (value / 100) * c
    return (
      <span className="score-ring" style={{ width: size, height: size }} data-tone={tone} aria-label={`Score ${value}`}>
        <svg width={size} height={size} viewBox={`0 0 ${size} ${size}`} role="img">
          <circle cx={size / 2} cy={size / 2} r={r} className="ring-track" strokeWidth={stroke} fill="none" />
          <circle
            cx={size / 2} cy={size / 2} r={r} className="ring-value" strokeWidth={stroke} fill="none"
            strokeDasharray={`${dash} ${c}`} strokeLinecap="round"
            transform={`rotate(-90 ${size / 2} ${size / 2})`}
          />
        </svg>
        <span className="score-ring-label">{label ?? value}</span>
      </span>
    )
  },
)
ScoreRing.displayName = 'ScoreRing'


----------------------------------------------------------------------------------------------------------

Dashboard/components/MiniSparkline.tsx


import React, { memo } from 'react'
import type { Tone } from '../types/dashboard.types'

interface MiniSparklineProps {
  data: number[]
  tone?: Tone
  width?: number
  height?: number
  variant?: 'bars' | 'line'
}

// Lightweight SVG sparkline (bars by default, matching Bloomberg-style micro charts).
export const MiniSparkline: React.FC<MiniSparklineProps> = memo(
  ({ data, tone = 'primary', width = 68, height = 30, variant = 'bars' }) => {
    const max = Math.max(...data, 1)
    if (variant === 'line') {
      const step = width / (data.length - 1)
      const pts = data.map((d, i) => `${i * step},${height - (d / max) * height}`).join(' ')
      return (
        <svg className="sparkline" width={width} height={height} data-tone={tone} aria-hidden="true">
          <polyline points={pts} fill="none" strokeWidth={1.5} className="spark-line" />
        </svg>
      )
    }
    const gap = 1.6
    const bw = (width - gap * (data.length - 1)) / data.length
    return (
      <svg className="sparkline" width={width} height={height} data-tone={tone} aria-hidden="true">
        {data.map((d, i) => {
          const h = Math.max(2, (d / max) * height)
          return (
            <rect
              key={i} className="spark-bar" x={i * (bw + gap)} y={height - h}
              width={bw} height={h} rx={0.8}
              style={{ animationDelay: `${i * 24}ms` }}
            />
          )
        })}
      </svg>
    )
  },
)
MiniSparkline.displayName = 'MiniSparkline'

-----------------------------------------------------------------------------------------------------

Dashboard/components/DashboardHeader.tsx

import React, { memo } from 'react'
import { Icon } from './Icon'
import { SessionClock } from './SessionClock'

export const DashboardHeader: React.FC = memo(() => {
  return (
    <header className="app-header" data-testid="app-header">
      <div className="brand">
        <span className="brand-mark" aria-hidden="true">
          <Icon name="zap" size={16} strokeWidth={2.4} />
        </span>
        <span className="brand-name">ROMALA<span className="brand-accent">AI</span></span>
        <span className="brand-tag">Trading Platform</span>
      </div>
      <nav className="header-meta" aria-label="System status">
        <span className="header-pill" data-tone="positive">
          <span className="live-dot" aria-hidden="true" /> ALL SYSTEMS LIVE
        </span>
        <span className="header-clock" data-testid="header-clock">
          <Icon name="clock" size={13} /> <SessionClock />
        </span>
      </nav>
    </header>
  )
})
DashboardHeader.displayName = 'DashboardHeader'


------------------------------------------------------------------------------------------------

Dashboard/components/KpiCardsRow.tsx

import React, { memo } from 'react'
import { KpiCard } from './KpiCard'
import { useDashboardContext } from '../providers/DashboardProvider'

export const KpiCardsRow: React.FC = memo(() => {
  const { data } = useDashboardContext()
  return (
    <section className="kpi-row" aria-label="Key performance indicators" data-testid="kpi-row">
      {data.kpis.map((k) => (
        <KpiCard key={k.id} data={k} />
      ))}
    </section>
  )
})
KpiCardsRow.displayName = 'KpiCardsRow'


----------------------------------------------------------------------------------------------------------

Dashboard/components/KpiCard.tsx

import React, { memo } from 'react'
import type { KpiCardData } from '../types/dashboard.types'
import { Icon } from './Icon'

interface KpiCardProps {
  data: KpiCardData
}

export const KpiCard: React.FC<KpiCardProps> = memo(({ data }) => {
  return (
    <article className="kpi-card" data-tone={data.tone} data-testid={`kpi-card-${data.id}`} tabIndex={0}>
      <div className="kpi-card-body">
        <span className="kpi-label">{data.label}</span>
        <span className="kpi-value" data-testid={`kpi-value-${data.id}`}>{data.value}</span>
        <span className="kpi-sub">{data.sub}</span>
      </div>
      <span className="kpi-icon" data-tone={data.tone} aria-hidden="true">
        <Icon name={data.icon} size={18} strokeWidth={2} />
      </span>
    </article>
  )
})
KpiCard.displayName = 'KpiCard'


-------------------------------------------------------------------------------------------------------------------

Dashboard/components/SessionClock.tsx

import React, { memo, useEffect, useState } from 'react'

// Live ticking clock (Phase 1 UI-only; local time).
export const SessionClock: React.FC = memo(() => {
  const [now, setNow] = useState<string>(() => new Date().toLocaleTimeString('en-GB'))
  useEffect(() => {
    const id = setInterval(() => setNow(new Date().toLocaleTimeString('en-GB')), 1000)
    return () => clearInterval(id)
  }, [])
  return <time className="session-clock" dateTime={now} data-testid="session-clock">{now}</time>
})
SessionClock.displayName = 'SessionClock'


-----------------------------------------------------------------------------------------------------------

Dashboard/components/KeyObjectives.tsx

import React, { memo } from 'react'
import { useDashboardContext } from '../providers/DashboardProvider'
import { Icon } from './Icon'

export const KeyObjectives: React.FC = memo(() => {
  const { data } = useDashboardContext()
  return (
    <div className="key-objectives" data-testid="key-objectives">
      <h3 className="panel-eyebrow">KEY OBJECTIVES</h3>
      <ul className="objective-list">
        {data.objectives.map((o) => (
          <li key={o} className="objective-item">
            <span className="objective-check" aria-hidden="true"><Icon name="check" size={12} strokeWidth={3} /></span>
            <span>{o}</span>
          </li>
        ))}
      </ul>
    </div>
  )
})
KeyObjectives.displayName = 'KeyObjectives'


--------------------------------------------------------------------------------------------------------

Dashboard/components/PipelineStatus.tsx

import React, { memo } from 'react'
import { useDashboardContext } from '../providers/DashboardProvider'
import { Icon } from './Icon'

export const PipelineStatus: React.FC = memo(() => {
  const { data } = useDashboardContext()
  return (
    <div className="pipeline" data-testid="pipeline-status" role="list" aria-label="AI pipeline status">
      {data.pipeline.map((stage, i) => (
        <React.Fragment key={stage.id}>
          <div className="pipeline-stage" role="listitem" data-tone={stage.tone} data-testid={`pipeline-${stage.id}`}>
            <span className="stage-node" data-tone={stage.tone}>
              <Icon name={stage.icon} size={18} strokeWidth={2} />
              <span className={`stage-check ${stage.done ? 'is-done' : 'is-pending'}`} aria-hidden="true">
                <Icon name={stage.done ? 'check' : 'circle'} size={9} strokeWidth={3} />
              </span>
            </span>
            <span className="stage-title">{stage.title}</span>
            <span className="stage-action" data-tone={stage.tone}>{stage.action}</span>
            <span className="stage-count">{stage.count}</span>
            <span className="stage-unit">{stage.unit}</span>
          </div>
          {i < data.pipeline.length - 1 && (
            <span className="pipeline-arrow" aria-hidden="true"><Icon name="arrow-right" size={14} /></span>
          )}
        </React.Fragment>
      ))}
    </div>
  )
})
PipelineStatus.displayName = 'PipelineStatus'


---------------------------------------------------------------------------------------------------------

Dashboard/components/LeftContextPanel.tsx

import React, { memo } from 'react'
import { useDashboardContext } from '../providers/DashboardProvider'

export const LeftContextPanel: React.FC = memo(() => {
  const { data } = useDashboardContext()
  return (
    <div className="context-panel" data-testid="left-context-panel">
      <table className="context-table">
        <tbody>
          {data.context.map((row) => (
            <tr key={row.label}>
              <th scope="row" className="context-key">{row.label}</th>
              <td className="context-val" data-tone={row.tone}>
                {row.badge ? <span className="ctx-badge" data-tone={row.tone}>{row.value}</span> : row.value}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
})
LeftContextPanel.displayName = 'LeftContextPanel'


-------------------------------------------------------------------------------------------------------------------

Dashboard/components/CapitalProgressBar.tsx

import React, { memo } from 'react'
import type { Tone } from '../types/dashboard.types'

interface CapitalProgressBarProps {
  value: number
  tone?: Tone
}

export const CapitalProgressBar: React.FC<CapitalProgressBarProps> = memo(({ value, tone = 'positive' }) => {
  return (
    <div
      className="progress-track" data-tone={tone} role="progressbar"
      aria-valuenow={value} aria-valuemin={0} aria-valuemax={100} data-testid="capital-progress"
    >
      <span className="progress-fill" style={{ width: `${Math.min(100, value)}%` }} />
    </div>
  )
})
CapitalProgressBar.displayName = 'CapitalProgressBar'


------------------------------------------------------------------------------------------------------------

Dashboard/components/StatsRow.tsx

import React, { memo } from 'react'
import { useDashboardContext } from '../providers/DashboardProvider'
import { MiniSparkline } from './MiniSparkline'

export const StatsRow: React.FC = memo(() => {
  const { data } = useDashboardContext()
  return (
    <section className="stats-row" aria-label="Runtime statistics" data-testid="stats-row">
      {data.stats.map((s) => (
        <article className="stat-card" key={s.id} data-tone={s.tone} data-testid={`stat-${s.id}`}>
          <header className="stat-head">
            <span className="stat-label">{s.label}</span>
            {s.window && <span className="stat-window">({s.window})</span>}
          </header>
          <div className="stat-body">
            <span className="stat-value">{s.value}</span>
            <MiniSparkline data={s.spark} tone={s.tone} />
          </div>
        </article>
      ))}
    </section>
  )
})
StatsRow.displayName = 'StatsRow'

---------------------------------------------------------------------------------------------------------

Dashboard/components/SessionInfo.tsx

import React, { memo } from 'react'
import type { SessionData } from '../types/dashboard.types'
import { SessionClock } from './SessionClock'

interface SessionInfoProps {
  session: SessionData
}

// Presentational session rows (composed by SessionInfoPanel).
export const SessionInfo: React.FC<SessionInfoProps> = memo(({ session }) => {
  return (
    <dl className="session-list" data-testid="session-info">
      <div className="session-row">
        <dt>Market Status</dt>
        <dd><span className="session-badge" data-state={session.marketStatus}>{session.marketStatus}</span></dd>
      </div>
      <div className="session-row">
        <dt>Session Time</dt>
        <dd className="mono"><SessionClock /></dd>
      </div>
      <div className="session-row"><dt>Time to Close</dt><dd className="mono">{session.timeToClose}</dd></div>
      <div className="session-row"><dt>Last Updated</dt><dd className="mono">{session.lastUpdated}</dd></div>
    </dl>
  )
})
SessionInfo.displayName = 'SessionInfo'


---------------------------------------------------------------------------------------------------------------

Dashboard/components/SessionInfoPanel.tsx

import React, { memo } from 'react'
import { useDashboardContext } from '../providers/DashboardProvider'
import { SessionInfo } from './SessionInfo'
import { Icon } from './Icon'

export const SessionInfoPanel: React.FC = memo(() => {
  const { data } = useDashboardContext()
  return (
    <div className="hero-panel" data-testid="session-info-panel">
      <h3 className="panel-title" data-tone="primary">
        <Icon name="calendar-clock" size={14} /> SESSION INFO
      </h3>
      <SessionInfo session={data.session} />
    </div>
  )
})
SessionInfoPanel.displayName = 'SessionInfoPanel'


------------------------------------------------------------------------------------------------------

Dashboard/components/RealTimeHealthPanel.tsx

import React, { memo } from 'react'
import { useDashboardContext } from '../providers/DashboardProvider'
import { RuntimeHealth } from './RuntimeHealth'
import { Icon } from './Icon'

export const RealTimeHealthPanel: React.FC = memo(() => {
  const { data } = useDashboardContext()
  return (
    <div className="hero-panel" data-testid="realtime-health-panel">
      <h3 className="panel-title" data-tone="positive">
        <Icon name="heart-pulse" size={14} /> REAL-TIME HEALTH
      </h3>
      <RuntimeHealth channels={data.health} />
    </div>
  )
})
RealTimeHealthPanel.displayName = 'RealTimeHealthPanel'


--------------------------------------------------------------------------------------------------

Dashboard/components/RuntimeHealth.tsx

import React, { memo } from 'react'
import type { HealthChannel } from '../types/dashboard.types'

interface RuntimeHealthProps {
  channels: HealthChannel[]
}

// Presentational list of health channels (composed by RealTimeHealthPanel).
export const RuntimeHealth: React.FC<RuntimeHealthProps> = memo(({ channels }) => {
  return (
    <ul className="health-list" data-testid="runtime-health">
      {channels.map((h) => (
        <li className="health-row" key={h.id}>
          <span className="health-label">{h.label}</span>
          <span className="health-state" data-state={h.state}>
            <span className="live-dot" aria-hidden="true" /> {h.state}
          </span>
          <span className="health-latency">{h.latencyMs}ms</span>
        </li>
      ))}
    </ul>
  )
})
RuntimeHealth.displayName = 'RuntimeHealth'


-----------------------------------------------------------------------------------------------

Dashboard/components/CapitalStatus.tsx

import React, { memo } from 'react'
import { useDashboardContext } from '../providers/DashboardProvider'
import { CapitalProgressBar } from './CapitalProgressBar'
import { Icon } from './Icon'
import { inr } from './format'

export const CapitalStatus: React.FC = memo(() => {
  const { data } = useDashboardContext()
  const c = data.capital
  return (
    <div className="hero-panel" data-testid="capital-status">
      <h3 className="panel-title" data-tone="positive">
        <Icon name="dollar-sign" size={14} /> CAPITAL STATUS
      </h3>
      <dl className="capital-list">
        <div className="capital-row"><dt>Available Capital</dt><dd>{inr(c.available)}</dd></div>
        <div className="capital-row"><dt>Allocated Capital</dt><dd>{inr(c.allocated)}</dd></div>
        <div className="capital-row"><dt>Reserved Capital</dt><dd>{inr(c.reserved)}</dd></div>
        <div className="capital-row"><dt>Risk Budget Used</dt><dd data-tone="positive">{c.riskBudgetUsedPct}%</dd></div>
      </dl>
      <CapitalProgressBar value={c.riskBudgetUsedPct} tone="positive" />
    </div>
  )
})
CapitalStatus.displayName = 'CapitalStatus'


----------------------------------------------------------------------------------------------------------------
Dashboard/components/AIInsights.tsx

import React, { memo } from 'react'
import type { AiInsight } from '../types/dashboard.types'

interface AIInsightsProps {
  insights: AiInsight[]
}

// Presentational insight list (composed by AiInsightsPanel).
export const AIInsights: React.FC<AIInsightsProps> = memo(({ insights }) => {
  return (
    <ul className="insight-list" data-testid="ai-insights">
      {insights.map((i) => (
        <li className="insight-item" key={i.id} data-tone={i.tone}>
          <span className="insight-caret" aria-hidden="true">›</span>
          <span className="insight-text">{i.text}</span>
        </li>
      ))}
    </ul>
  )
})
AIInsights.displayName = 'AIInsights'


-------------------------------------------------------------------------------------------------------

Dashboard/components/BottomStatusBar.tsx

import React, { memo } from 'react'
import { useDashboardContext } from '../providers/DashboardProvider'

export const BottomStatusBar: React.FC = memo(() => {
  const { data } = useDashboardContext()
  const online = data.health.filter((h) => h.state === 'LIVE').length
  const avgLatency = Math.round(data.health.reduce((s, h) => s + h.latencyMs, 0) / data.health.length)
  return (
    <div className="bottom-status-bar" data-testid="bottom-status-bar">
      <span className="bsb-item" data-tone="positive"><span className="live-dot" /> ENGINE RUNNING</span>
      <span className="bsb-sep" />
      <span className="bsb-item">{online}/{data.health.length} channels online</span>
      <span className="bsb-sep" />
      <span className="bsb-item">Avg latency <b>{avgLatency}ms</b></span>
      <span className="bsb-sep" />
      <span className="bsb-item">Strategies <b>12</b></span>
      <span className="bsb-spacer" />
      <span className="bsb-item bsb-muted">Romala Engine v2 · Phase-1 UI</span>
    </div>
  )
})
BottomStatusBar.displayName = 'BottomStatusBar'

-------------------------------------------------------------------------------------------------------------

Dashboard/components/AiInsightsPanel.tsx

import React, { memo } from 'react'
import { useDashboardContext } from '../providers/DashboardProvider'
import { AIInsights } from './AIInsights'
import { Icon } from './Icon'

export const AiInsightsPanel: React.FC = memo(() => {
  const { data } = useDashboardContext()
  return (
    <div className="hero-panel" data-testid="ai-insights-panel">
      <h3 className="panel-title" data-tone="accent">
        <Icon name="sparkles" size={14} /> AI INSIGHTS <span className="panel-live">(LIVE)</span>
      </h3>
      <AIInsights insights={data.insights} />
      <button type="button" className="insight-more" data-testid="view-all-insights">
        View All Insights <Icon name="arrow-right" size={12} />
      </button>
    </div>
  )
})
AiInsightsPanel.displayName = 'AiInsightsPanel'


----------------------------------------------------------------------------------------------------------

Dashboard/components/TradingObjectiveSection.tsx

import React, { memo } from 'react'
import { LeftContextPanel } from './LeftContextPanel'
import { PipelineStatus } from './PipelineStatus'
import { KeyObjectives } from './KeyObjectives'
import { StatsRow } from './StatsRow'
import { CapitalStatus } from './CapitalStatus'
import { AiInsightsPanel } from './AiInsightsPanel'
import { RealTimeHealthPanel } from './RealTimeHealthPanel'
import { SessionInfoPanel } from './SessionInfoPanel'
import { BottomStatusBar } from './BottomStatusBar'
import { Icon } from './Icon'

// Section 2 — "Romala's Live AI Trading" hero. Fits within one viewport, no inner scroll.
export const TradingObjectiveSection: React.FC = memo(() => {
  return (
    <section className="hero" aria-label="Romala live AI trading" data-testid="trading-objective-section">
      <header className="hero-header">
        <h2 className="hero-title">
          <span className="hero-title-mark" aria-hidden="true"><Icon name="target" size={18} strokeWidth={2.2} /></span>
          LIVE AI TRADING OBJECTIVE
        </h2>
        <span className="hero-live" data-testid="hero-live-badge">
          <span className="live-dot" aria-hidden="true" /> LIVE
        </span>
      </header>

      <div className="hero-top">
        <LeftContextPanel />
        <div className="hero-pipeline-wrap">
          <h3 className="panel-eyebrow">PIPELINE STATUS</h3>
          <PipelineStatus />
        </div>
        <KeyObjectives />
      </div>

      <StatsRow />

      <div className="hero-bottom">
        <CapitalStatus />
        <AiInsightsPanel />
        <RealTimeHealthPanel />
        <SessionInfoPanel />
      </div>

      <BottomStatusBar />
    </section>
  )
})
TradingObjectiveSection.displayName = 'TradingObjectiveSection'


-------------------------------------------------------------------------------------------------------

Dashboard/components/ActiveOpportunityPool.tsx

import React, { memo, useMemo } from 'react'
import { useDashboardContext } from '../providers/DashboardProvider'
import { Icon } from './Icon'
import { ScoreRing } from './ScoreRing'
import { inr } from './format'
import type { Opportunity, OpportunityDetail } from '../types/dashboard.types'

const ASSET_CHIPS = [
  { id: 'STOCK', label: 'Stocks', tone: 'positive' },
  { id: 'STOCK OPTION', label: 'Stock Options', tone: 'primary' },
  { id: 'INDEX OPTION', label: 'Index Options', tone: 'accent' },
  { id: 'FUTURE', label: 'Futures', tone: 'warning' },
  { id: 'ETF', label: 'ETF', tone: 'muted' },
] as const

const scoreTone = (s: number) => (s >= 90 ? 'positive' : s >= 80 ? 'primary' : s >= 75 ? 'warning' : 'danger')

/* ---------- Universe coverage ring ---------- */
const UniverseRing: React.FC<{ pct: number; scanned: number; total: number }> = memo(({ pct, scanned, total }) => {
  const size = 62, stroke = 6, r = (size - stroke) / 2, c = 2 * Math.PI * r
  return (
    <div className="universe-card" data-testid="universe-coverage">
      <div className="universe-text">
        <span className="summary-label">UNIVERSE COVERAGE</span>
        <span className="universe-pct">{pct}%</span>
        <span className="summary-sub">{scanned.toLocaleString('en-IN')} / {total.toLocaleString('en-IN')}</span>
      </div>
      <span className="universe-ring" style={{ width: size, height: size }}>
        <svg width={size} height={size}>
          <circle cx={size / 2} cy={size / 2} r={r} className="ring-track" strokeWidth={stroke} fill="none" />
          <circle cx={size / 2} cy={size / 2} r={r} className="ring-value" data-tone="positive" strokeWidth={stroke}
            fill="none" strokeDasharray={`${(pct / 100) * c} ${c}`} strokeLinecap="round"
            transform={`rotate(-90 ${size / 2} ${size / 2})`} />
        </svg>
      </span>
    </div>
  )
})
UniverseRing.displayName = 'UniverseRing'

/* ---------- Candle chart (SVG) ---------- */
const CandleChart: React.FC<{ candles: OpportunityDetail['candles'] }> = memo(({ candles }) => {
  const w = 300, h = 110, pad = 6
  const hi = Math.max(...candles.map((k) => k.h)), lo = Math.min(...candles.map((k) => k.l))
  const y = (v: number) => pad + (1 - (v - lo) / (hi - lo)) * (h - pad * 2)
  const step = w / candles.length
  const bw = step * 0.5
  const ema = candles.map((k, i) => {
    const slice = candles.slice(Math.max(0, i - 3), i + 1)
    return slice.reduce((s, x) => s + x.c, 0) / slice.length
  })
  return (
    <svg className="candle-chart" viewBox={`0 0 ${w} ${h}`} width="100%" height={h} data-testid="candle-chart">
      {candles.map((k, i) => {
        const cx = i * step + step / 2
        const up = k.c >= k.o
        return (
          <g key={i} className={up ? 'candle-up' : 'candle-down'}>
            <line x1={cx} x2={cx} y1={y(k.h)} y2={y(k.l)} strokeWidth={1} />
            <rect x={cx - bw / 2} y={y(Math.max(k.o, k.c))} width={bw}
              height={Math.max(1.5, Math.abs(y(k.o) - y(k.c)))} />
          </g>
        )
      })}
      <polyline className="ema-line" fill="none" strokeWidth={1.4}
        points={ema.map((v, i) => `${i * step + step / 2},${y(v)}`).join(' ')} />
    </svg>
  )
})
CandleChart.displayName = 'CandleChart'

/* ---------- Details drawer ---------- */
const DetailsDrawer: React.FC<{ opp: Opportunity; detail: OpportunityDetail }> = memo(({ opp, detail }) => {
  return (
    <aside className="details-drawer" data-testid="details-drawer" aria-label={`Details for ${opp.symbol}`}>
      <header className="drawer-head">
        <button className="drawer-star" type="button" aria-label="Toggle favourite"><Icon name="star" size={15} /></button>
        <div className="drawer-title">
          <span className="drawer-symbol">{opp.symbol}</span>
          <span className="drawer-meta">{opp.exchange} · {opp.assetType}</span>
        </div>
        <span className={`dir-badge ${opp.direction === 'BUY' ? 'is-buy' : 'is-sell'}`}>{opp.direction}</span>
        <ScoreRing value={opp.score} size={42} stroke={4} tone={scoreTone(opp.score)} />
        <button className="drawer-close" type="button" aria-label="Close details" data-testid="drawer-close"><Icon name="x" size={16} /></button>
      </header>

      <nav className="drawer-tabs" role="tablist">
        {['OVERVIEW', 'ANALYSIS', 'RISK', 'CAPITAL', 'HISTORY'].map((t, i) => (
          <button key={t} role="tab" aria-selected={i === 0} className={`drawer-tab ${i === 0 ? 'is-active' : ''}`}>{t}</button>
        ))}
      </nav>

      <div className="drawer-body">
        <div className="drawer-grid">
          <div>
            <h4 className="drawer-eyebrow">Score Breakdown</h4>
            <ul className="factor-list">
              {detail.factors.map((f) => (
                <li className="factor-row" key={f.label}>
                  <span className="factor-label">{f.label}</span>
                  <span className="factor-bar"><span className="factor-fill" data-tone={scoreTone(f.value)} style={{ width: `${f.value}%` }} /></span>
                  <span className="factor-val">{f.value}/100</span>
                </li>
              ))}
            </ul>
            <div className="overall-score">
              <span>Overall Score</span>
              <b data-tone={scoreTone(detail.overall)}>{detail.overall}<small>/100</small></b>
            </div>
          </div>
          <div>
            <h4 className="drawer-eyebrow">Market Context</h4>
            <dl className="context-mini">
              <div><dt>Regime</dt><dd data-tone="positive">{detail.context.regime}</dd></div>
              <div><dt>Volatility</dt><dd data-tone="warning">{detail.context.volatility}</dd></div>
              <div><dt>Volume</dt><dd data-tone="positive">{detail.context.volume}</dd></div>
              <div><dt>Market Breadth</dt><dd data-tone="positive">{detail.context.breadth}</dd></div>
              <div><dt>Sentiment</dt><dd data-tone="positive">{detail.context.sentiment}</dd></div>
            </dl>
          </div>
        </div>

        <div className="chart-block">
          <div className="chart-head">
            <span className="drawer-eyebrow">Price Chart (15m)</span>
            <span className="chart-legend"><i className="lg lg-a" />EMA20 <i className="lg lg-b" />EMA50</span>
          </div>
          <CandleChart candles={detail.candles} />
        </div>

        <h4 className="drawer-eyebrow">Key Levels</h4>
        <ul className="level-list">
          {detail.levels.map((l) => (
            <li className="level-item" key={l.label} data-tone={l.tone}>
              <span className="level-dot" /> <span className="level-label">{l.label}</span>
              <span className="level-val">{inr(l.value)}</span>
            </li>
          ))}
        </ul>
      </div>

      <footer className="drawer-actions">
        <button type="button" className="btn btn-ghost" data-testid="view-details-btn">VIEW DETAILS</button>
        <button type="button" className="btn btn-primary" data-testid="allocate-capital-btn">ALLOCATE CAPITAL</button>
      </footer>
    </aside>
  )
})
DetailsDrawer.displayName = 'DetailsDrawer'

/* ---------- Main ---------- */
export const ActiveOpportunityPool: React.FC = memo(() => {
  const { data, selectedOpportunityId, selectOpportunity, assetFilter, setAssetFilter } = useDashboardContext()
  const pool = data.pool

  const rows = useMemo(
    () => (assetFilter === 'All' ? pool.opportunities : pool.opportunities.filter((o) => o.assetType === assetFilter)),
    [pool.opportunities, assetFilter],
  )
  const selected = pool.opportunities.find((o) => o.id === selectedOpportunityId) ?? pool.opportunities[0]

  return (
    <section className="pool" aria-label="Active opportunity pool" data-testid="active-opportunity-pool">
      <header className="pool-header">
        <div className="pool-title-wrap">
          <h2 className="pool-title">ACTIVE OPPORTUNITY POOL</h2>
          <span className="pool-count">{pool.opportunities.length}</span>
          <span className="hero-live"><span className="live-dot" /> LIVE</span>
          <p className="pool-sub">Unified view of all AI-identified opportunities competing for capital allocation</p>
        </div>
        <div className="pool-tools">
          <label className="pool-search">
            <Icon name="search" size={14} />
            <input type="text" placeholder="Search symbol / strategy..." data-testid="pool-search" aria-label="Search opportunities" />
          </label>
          <button type="button" className="tool-btn" data-testid="filters-btn"><Icon name="filter" size={14} /> Filters</button>
          <button type="button" className="tool-btn"><Icon name="columns" size={14} /> Columns</button>
          <button type="button" className="tool-btn icon-only" aria-label="Fullscreen"><Icon name="maximize" size={14} /></button>
        </div>
      </header>

      <div className="pool-summary">
        {pool.summary.map((s) => (
          <article className="summary-card" key={s.id} data-tone={s.tone} data-testid={`pool-summary-${s.id}`}>
            <span className="summary-icon" data-tone={s.tone}><Icon name={s.icon} size={16} /></span>
            <div className="summary-body">
              <span className="summary-label">{s.label}</span>
              <span className="summary-value">{s.value}</span>
              <span className="summary-sub">{s.sub}</span>
            </div>
          </article>
        ))}
        <UniverseRing pct={pool.universeCoveragePct} scanned={pool.universeScanned} total={pool.universeTotal} />
      </div>

      <div className="pool-main">
        <div className="pool-left">
          <div className="filter-bar" data-testid="filter-bar">
            <label className="filter-select">
              <span className="filter-cap">ASSET TYPE</span>
              <select value={assetFilter} onChange={(e) => setAssetFilter(e.target.value)} data-testid="asset-type-filter">
                <option value="All">All</option>
                {ASSET_CHIPS.map((c) => <option key={c.id} value={c.id}>{c.label}</option>)}
              </select>
            </label>
            <div className="filter-chips">
              {ASSET_CHIPS.map((c) => (
                <button key={c.id} type="button" data-tone={c.tone}
                  className={`chip ${assetFilter === c.id ? 'is-active' : ''}`}
                  onClick={() => setAssetFilter(assetFilter === c.id ? 'All' : c.id)}
                  data-testid={`chip-${c.id}`}>
                  <span className="chip-dot" /> {c.label}
                </button>
              ))}
            </div>
            {(['DIRECTION', 'STRATEGY', 'REGIME'] as const).map((f) => (
              <label className="filter-select" key={f}>
                <span className="filter-cap">{f}</span>
                <select defaultValue="All" aria-label={f}><option>All</option></select>
              </label>
            ))}
            <button type="button" className="clear-all" onClick={() => setAssetFilter('All')} data-testid="clear-all">CLEAR ALL</button>
          </div>

          <div className="table-scroll">
            <table className="opp-table" data-testid="opp-table">
              <thead>
                <tr>
                  <th>RANK</th><th>SYMBOL</th><th>TYPE</th><th>DIRECTION</th><th>STRATEGY</th>
                  <th className="th-sort">SCORE ▾</th><th>PROB.</th><th>EV (R)</th><th>CAPITAL REQ.</th><th>STATUS</th><th>UPDATED</th><th aria-label="details" />
                </tr>
              </thead>
              <tbody>
                {rows.map((o) => (
                  <tr key={o.id} className={o.id === selectedOpportunityId ? 'is-selected' : ''}
                    onClick={() => selectOpportunity(o.id)} data-testid={`opp-row-${o.id}`} tabIndex={0}
                    onKeyDown={(e) => { if (e.key === 'Enter') selectOpportunity(o.id) }}>
                    <td>
                      <div className="rank-cell">
                        <button className={`row-star ${o.starred ? 'is-on' : ''}`} type="button" aria-label="favourite" onClick={(e) => e.stopPropagation()}><Icon name="star" size={12} /></button>
                        <span className="rank-num">{o.rank}</span>
                        {o.rankDelta !== 0 && (
                          <span className={`rank-delta ${o.rankDelta > 0 ? 'up' : 'down'}`}>
                            <Icon name={o.rankDelta > 0 ? 'arrow-up' : 'arrow-down'} size={9} />{Math.abs(o.rankDelta)}
                          </span>
                        )}
                      </div>
                    </td>
                    <td><div className="sym-cell"><span className="sym-name">{o.symbol}</span><span className="sym-exch">{o.exchange}</span></div></td>
                    <td><span className="type-badge" data-type={o.assetType}>{o.assetType}</span></td>
                    <td><span className={`dir-badge sm ${o.direction === 'BUY' ? 'is-buy' : 'is-sell'}`}>{o.direction}<Icon name={o.direction === 'BUY' ? 'arrow-up' : 'arrow-down'} size={10} /></span></td>
                    <td><div className="strat-cell"><span className="strat-name">{o.strategy}</span><span className="strat-kind">{o.strategyKind}</span></div></td>
                    <td><ScoreRing value={o.score} size={34} stroke={3} tone={scoreTone(o.score)} /></td>
                    <td>
                      <div className="prob-cell">
                        <span className="prob-pct">{o.probability}%</span>
                        <span className="prob-bar"><span className="prob-fill" data-tone={scoreTone(o.probability)} style={{ width: `${o.probability}%` }} /></span>
                        <span className="prob-label">{o.probabilityLabel}</span>
                      </div>
                    </td>
                    <td><span className="ev-val">{o.ev.toFixed(2)}</span></td>
                    <td><div className="cap-cell"><span>{inr(o.capitalReq)}</span><span className="cap-qty">Qty: {o.qty}</span></div></td>
                    <td><span className="status-badge" data-status={o.status}>{o.status}</span></td>
                    <td><div className="upd-cell"><span className="mono">{o.updated}</span><span className="upd-ago">{o.updatedAgo}</span></div></td>
                    <td><button className="row-chevron" type="button" aria-label="Open details"><Icon name="chevron-right" size={16} /></button></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <footer className="pool-footer">
            <span className="pool-footer-info">Showing 1 to {rows.length} of {pool.opportunities.length} opportunities</span>
            <div className="pager">
              <button className="pg-btn" aria-label="First"><Icon name="chevrons-left" size={14} /></button>
              <button className="pg-btn" aria-label="Prev"><Icon name="chevron-left" size={14} /></button>
              <span className="pg-num is-active">1</span>
              <button className="pg-btn" aria-label="Next"><Icon name="chevron-right" size={14} /></button>
              <button className="pg-btn" aria-label="Last"><Icon name="chevrons-right" size={14} /></button>
            </div>
            <label className="rows-per-page">Rows per page:
              <select defaultValue="25" aria-label="Rows per page"><option>25</option><option>50</option></select>
            </label>
          </footer>
        </div>

        <DetailsDrawer opp={selected} detail={pool.selectedDetail} />
      </div>
    </section>
  )
})
ActiveOpportunityPool.displayName = 'ActiveOpportunityPool'


---------------------------------------------------------------------------------------------------------------------

Dashboard/app/page.tsx

import React from 'react'
import { KpiCardsRow } from '../components/KpiCardsRow'
import { TradingObjectiveSection } from '../components/TradingObjectiveSection'
import { ActiveOpportunityPool } from '../components/ActiveOpportunityPool'

// Page assembly only — the three Phase-1 sections.
const DashboardPage: React.FC = () => {
  return (
    <div className="dashboard-page" data-testid="dashboard-page">
      <KpiCardsRow />
      <TradingObjectiveSection />
      <ActiveOpportunityPool />
    </div>
  )
}

export default DashboardPage


-----------------------------------------------------------------------------------------------

Dashboard/app/layout.tsx

import React from 'react'
import { DashboardProvider } from '../providers/DashboardProvider'
import { DashboardHeader } from '../components/DashboardHeader'

// Dashboard shell: provider + header + page slot. Assembly only.
const DashboardLayout: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  return (
    <DashboardProvider>
      <div className="dashboard-root" data-testid="dashboard-root">
        <DashboardHeader />
        <main className="dashboard-main">{children}</main>
      </div>
    </DashboardProvider>
  )
}

export default DashboardLayout
-----------------------------------------------------------------------------------------------------------------

Dashboard/styles/dashboard.css

/* ============================================================
   ROMALA AI · Trading Dashboard — Phase 1 styles
   Design tokens + all component styling (no inline styles)
   ============================================================ */
@import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Sans:wght@400;500;600;700&family=IBM+Plex+Mono:wght@400;500;600&display=swap');

:root {
  /* surfaces */
  --background: #060910;
  --surface: #080c14;
  --card-bg: #0d131f;
  --card-bg-2: #111826;
  --card-hover: #141c2b;
  --border: #1b2434;
  --border-soft: #151d2a;
  --border-strong: #26334a;

  /* text */
  --text-primary: #e7eef7;
  --text-secondary: #8494a9;
  --text-muted: #5a6577;

  /* accents */
  --primary: #3b82f6;
  --primary-glow: rgba(59, 130, 246, 0.35);
  --accent: #b06bff;
  --accent-glow: rgba(176, 107, 255, 0.3);
  --positive: #22c55e;
  --positive-glow: rgba(34, 197, 94, 0.32);
  --warning: #f5a524;
  --danger: #f2555a;
  --cyan: #22d3ee;
  --muted: #6b7688;

  --radius: 8px;
  --radius-sm: 6px;
  --gap: 10px;

  --font-sans: 'IBM Plex Sans', -apple-system, sans-serif;
  --font-mono: 'IBM Plex Mono', 'SF Mono', monospace;
}

/* tone → color map */
[data-tone='positive'] { --tone: var(--positive); --tone-glow: var(--positive-glow); }
[data-tone='primary']  { --tone: var(--primary);  --tone-glow: var(--primary-glow); }
[data-tone='accent']   { --tone: var(--accent);   --tone-glow: var(--accent-glow); }
[data-tone='warning']  { --tone: var(--warning);  --tone-glow: rgba(245,165,36,.3); }
[data-tone='danger']   { --tone: var(--danger);   --tone-glow: rgba(242,85,90,.3); }
[data-tone='muted']    { --tone: var(--muted);    --tone-glow: rgba(107,118,136,.2); }

* { box-sizing: border-box; margin: 0; padding: 0; }
html, body, #root { height: 100%; }

body {
  font-family: var(--font-sans);
  background: var(--background);
  color: var(--text-primary);
  font-size: 13px;
  line-height: 1.35;
  -webkit-font-smoothing: antialiased;
  background-image:
    radial-gradient(1100px 600px at 15% -10%, rgba(59,130,246,.07), transparent 60%),
    radial-gradient(900px 500px at 100% 0%, rgba(176,107,255,.06), transparent 55%);
}

::selection { background: var(--primary-glow); color: #fff; }

::-webkit-scrollbar { width: 9px; height: 9px; }
::-webkit-scrollbar-thumb { background: #202b3d; border-radius: 6px; }
::-webkit-scrollbar-track { background: transparent; }

.mono { font-family: var(--font-mono); font-variant-numeric: tabular-nums; }

/* ---------- live dot ---------- */
.live-dot {
  width: 7px; height: 7px; border-radius: 50%;
  background: var(--positive);
  box-shadow: 0 0 0 0 var(--positive-glow);
  display: inline-block;
  animation: pulse 1.8s ease-out infinite;
}
@keyframes pulse {
  0% { box-shadow: 0 0 0 0 var(--positive-glow); }
  70% { box-shadow: 0 0 0 6px transparent; }
  100% { box-shadow: 0 0 0 0 transparent; }
}

/* ============================================================ SHELL */
.dashboard-root { min-height: 100%; display: flex; flex-direction: column; }
.dashboard-main { flex: 1; padding: 12px 16px 22px; }
.dashboard-page { display: flex; flex-direction: column; gap: 12px; max-width: 1920px; margin: 0 auto; }

.app-header {
  height: 44px; display: flex; align-items: center; justify-content: space-between;
  padding: 0 16px; border-bottom: 1px solid var(--border);
  background: linear-gradient(180deg, #0a0f1a, #070a11);
  position: sticky; top: 0; z-index: 50;
}
.brand { display: flex; align-items: center; gap: 9px; }
.brand-mark {
  width: 26px; height: 26px; border-radius: 7px; display: grid; place-items: center;
  background: linear-gradient(135deg, var(--primary), var(--cyan)); color: #04101c;
}
.brand-name { font-weight: 700; letter-spacing: .5px; font-size: 15px; }
.brand-accent { color: var(--cyan); }
.brand-tag { color: var(--text-muted); font-size: 11px; border-left: 1px solid var(--border); padding-left: 9px; }
.header-meta { display: flex; align-items: center; gap: 14px; }
.header-pill {
  display: inline-flex; align-items: center; gap: 6px; font-size: 10.5px; font-weight: 600;
  color: var(--positive); letter-spacing: .6px;
  padding: 4px 9px; border: 1px solid rgba(34,197,94,.25); border-radius: 20px; background: rgba(34,197,94,.06);
}
.header-clock { display: inline-flex; align-items: center; gap: 6px; color: var(--text-secondary); font-family: var(--font-mono); font-size: 12px; }

/* ============================================================ SECTION 1 · KPI ROW */
.kpi-row { display: grid; grid-template-columns: repeat(7, 1fr); gap: 10px; }
.kpi-card {
  min-height: 64px; display: flex; align-items: center; justify-content: space-between; gap: 8px;
  background: linear-gradient(180deg, var(--card-bg-2), var(--card-bg));
  border: 1px solid var(--border); border-radius: var(--radius);
  padding: 9px 12px; position: relative; overflow: hidden;
  transition: transform .16s ease, border-color .16s ease, box-shadow .16s ease;
}
.kpi-card::before { content:''; position:absolute; left:0; top:0; bottom:0; width:2px; background: var(--tone); opacity:.8; }
.kpi-card:hover { transform: translateY(-2px); border-color: var(--border-strong); box-shadow: 0 8px 22px rgba(0,0,0,.4); }
.kpi-card:focus-visible { outline: 2px solid var(--tone); outline-offset: 1px; }
.kpi-card-body { display: flex; flex-direction: column; gap: 1px; min-width: 0; }
.kpi-label { font-size: 9.5px; letter-spacing: .7px; text-transform: uppercase; color: var(--text-muted); font-weight: 600; white-space: nowrap; }
.kpi-value { font-size: 21px; font-weight: 700; font-family: var(--font-mono); color: var(--tone); line-height: 1.1; letter-spacing: -.5px; }
.kpi-sub { font-size: 10px; color: var(--text-secondary); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.kpi-icon {
  flex-shrink: 0; width: 34px; height: 34px; border-radius: 8px; display: grid; place-items: center;
  color: var(--tone); background: color-mix(in srgb, var(--tone) 12%, transparent);
  border: 1px solid color-mix(in srgb, var(--tone) 28%, transparent);
}

/* ============================================================ SECTION 2 · HERO */
.hero {
  border: 1px solid var(--border-strong); border-radius: 12px;
  background:
    radial-gradient(700px 300px at 12% 0%, rgba(59,130,246,.08), transparent 60%),
    linear-gradient(180deg, #0b111d, #090d16);
  box-shadow: 0 0 0 1px rgba(59,130,246,.05), 0 18px 50px rgba(0,0,0,.4);
  padding: 12px 14px; display: flex; flex-direction: column; gap: 11px;
  position: relative; overflow: hidden;
}
.hero-header { display: flex; align-items: center; gap: 12px; }
.hero-title { display: flex; align-items: center; gap: 9px; font-size: 15px; font-weight: 700; letter-spacing: .7px; color: var(--text-primary); }
.hero-title-mark { width: 26px; height: 26px; border-radius: 7px; display: grid; place-items: center; color: var(--cyan); background: rgba(34,211,238,.12); border: 1px solid rgba(34,211,238,.3); }
.hero-live {
  display: inline-flex; align-items: center; gap: 6px; font-size: 10px; font-weight: 700; letter-spacing: .7px;
  color: var(--positive); background: rgba(34,197,94,.09); border: 1px solid rgba(34,197,94,.3);
  padding: 3px 9px; border-radius: 20px;
}

.hero-top { display: grid; grid-template-columns: 300px 1fr 250px; gap: 14px; align-items: start; }

.panel-eyebrow { font-size: 9.5px; letter-spacing: 1px; text-transform: uppercase; color: var(--text-muted); font-weight: 700; margin-bottom: 8px; }

/* left context */
.context-panel { border: 1px solid var(--border); border-radius: var(--radius); background: var(--card-bg); overflow: hidden; }
.context-table { width: 100%; border-collapse: collapse; }
.context-table tr { border-bottom: 1px solid var(--border-soft); }
.context-table tr:last-child { border-bottom: 0; }
.context-key { text-align: left; font-weight: 500; color: var(--text-muted); font-size: 10.5px; text-transform: uppercase; letter-spacing: .4px; padding: 7px 10px; white-space: nowrap; }
.context-val { text-align: right; padding: 7px 10px; font-size: 11.5px; font-weight: 600; color: var(--text-primary); }
.context-val[data-tone] { color: var(--tone); }
.ctx-badge { display: inline-block; padding: 2px 8px; border-radius: 5px; background: color-mix(in srgb, var(--tone) 14%, transparent); color: var(--tone); border: 1px solid color-mix(in srgb, var(--tone) 30%, transparent); font-family: var(--font-mono); font-size: 10.5px; }

/* pipeline */
.hero-pipeline-wrap { min-width: 0; }
.pipeline { display: flex; align-items: flex-start; justify-content: space-between; gap: 2px; }
.pipeline-stage { display: flex; flex-direction: column; align-items: center; gap: 3px; text-align: center; flex: 1; min-width: 0; }
.stage-node {
  position: relative; width: 44px; height: 44px; border-radius: 12px; display: grid; place-items: center;
  color: var(--tone); background: color-mix(in srgb, var(--tone) 10%, var(--card-bg));
  border: 1.5px solid color-mix(in srgb, var(--tone) 40%, transparent);
  box-shadow: 0 0 16px -6px var(--tone-glow); transition: transform .16s ease;
}
.pipeline-stage:hover .stage-node { transform: translateY(-2px) scale(1.04); }
.stage-check { position: absolute; right: -3px; bottom: -3px; width: 15px; height: 15px; border-radius: 50%; display: grid; place-items: center; border: 2px solid var(--card-bg); }
.stage-check.is-done { background: var(--positive); color: #04140a; }
.stage-check.is-pending { background: var(--warning); color: #1a1100; }
.stage-title { font-size: 9px; font-weight: 700; letter-spacing: .4px; color: var(--text-primary); margin-top: 2px; }
.stage-action { font-size: 9.5px; color: var(--tone); font-weight: 600; }
.stage-count { font-size: 15px; font-weight: 700; font-family: var(--font-mono); color: var(--text-primary); }
.stage-unit { font-size: 9px; color: var(--text-muted); }
.pipeline-arrow { color: var(--border-strong); margin-top: 14px; flex-shrink: 0; }

/* objectives */
.objective-list { list-style: none; display: flex; flex-direction: column; gap: 6px; }
.objective-item { display: flex; align-items: center; gap: 8px; font-size: 11.5px; color: var(--text-secondary); }
.objective-check { width: 16px; height: 16px; border-radius: 5px; flex-shrink: 0; display: grid; place-items: center; background: rgba(34,197,94,.12); color: var(--positive); border: 1px solid rgba(34,197,94,.3); }

/* stats row */
.stats-row { display: grid; grid-template-columns: repeat(7, 1fr); gap: 10px; }
.stat-card { background: var(--card-bg); border: 1px solid var(--border); border-radius: var(--radius); padding: 8px 10px; display: flex; flex-direction: column; gap: 5px; position: relative; overflow: hidden; transition: border-color .16s ease; }
.stat-card:hover { border-color: color-mix(in srgb, var(--tone) 45%, var(--border)); }
.stat-head { display: flex; align-items: baseline; gap: 4px; }
.stat-label { font-size: 9px; text-transform: uppercase; letter-spacing: .5px; color: var(--text-muted); font-weight: 600; line-height: 1.2; }
.stat-window { font-size: 8.5px; color: var(--text-muted); }
.stat-body { display: flex; align-items: flex-end; justify-content: space-between; gap: 6px; }
.stat-value { font-size: 20px; font-weight: 700; font-family: var(--font-mono); color: var(--tone); letter-spacing: -.5px; }

/* sparkline */
.sparkline .spark-bar { fill: var(--tone); opacity: .85; animation: spark-grow .5s ease both; transform-origin: bottom; }
@keyframes spark-grow { from { transform: scaleY(0); opacity: 0; } to { transform: scaleY(1); opacity: .85; } }
.sparkline .spark-line { stroke: var(--tone); }

/* hero bottom panels */
.hero-bottom { display: grid; grid-template-columns: repeat(4, 1fr); gap: 12px; }
.hero-panel { background: var(--card-bg); border: 1px solid var(--border); border-radius: var(--radius); padding: 10px 12px; display: flex; flex-direction: column; gap: 8px; }
.panel-title { display: flex; align-items: center; gap: 6px; font-size: 10px; font-weight: 700; letter-spacing: .7px; color: var(--tone); text-transform: uppercase; }
.panel-live { color: var(--text-muted); font-weight: 500; }

.capital-list { display: flex; flex-direction: column; gap: 6px; }
.capital-row { display: flex; justify-content: space-between; align-items: center; font-size: 11.5px; }
.capital-row dt { color: var(--text-secondary); }
.capital-row dd { font-family: var(--font-mono); font-weight: 600; color: var(--text-primary); }
.capital-row dd[data-tone] { color: var(--tone); }
.progress-track { height: 7px; border-radius: 6px; background: #131b28; overflow: hidden; margin-top: 2px; }
.progress-fill { display: block; height: 100%; border-radius: 6px; background: linear-gradient(90deg, color-mix(in srgb, var(--tone) 60%, #000), var(--tone)); animation: grow-w 1s ease both; }
@keyframes grow-w { from { width: 0 !important; } }

.health-list { list-style: none; display: flex; flex-direction: column; gap: 7px; }
.health-row { display: grid; grid-template-columns: 1fr auto auto; align-items: center; gap: 10px; font-size: 11.5px; }
.health-label { color: var(--text-secondary); }
.health-state { display: inline-flex; align-items: center; gap: 5px; font-size: 9.5px; font-weight: 700; letter-spacing: .5px; color: var(--positive); }
.health-state[data-state='DEGRADED'] { color: var(--warning); }
.health-state[data-state='DOWN'] { color: var(--danger); }
.health-latency { font-family: var(--font-mono); color: var(--text-muted); font-size: 11px; min-width: 34px; text-align: right; }

.session-list { display: flex; flex-direction: column; gap: 7px; }
.session-row { display: flex; justify-content: space-between; align-items: center; font-size: 11.5px; }
.session-row dt { color: var(--text-secondary); }
.session-row dd { font-family: var(--font-mono); font-weight: 600; color: var(--text-primary); }
.session-badge { font-size: 10px; font-weight: 700; letter-spacing: .5px; padding: 2px 8px; border-radius: 5px; background: rgba(34,197,94,.12); color: var(--positive); border: 1px solid rgba(34,197,94,.3); }
.session-badge[data-state='CLOSED'] { background: rgba(242,85,90,.12); color: var(--danger); border-color: rgba(242,85,90,.3); }

.insight-list { list-style: none; display: flex; flex-direction: column; gap: 6px; }
.insight-item { display: flex; gap: 7px; font-size: 11.5px; color: var(--text-secondary); }
.insight-caret { color: var(--tone); font-weight: 700; }
.insight-more { align-self: flex-start; margin-top: 2px; background: none; border: none; color: var(--primary); font-size: 11px; font-weight: 600; cursor: pointer; display: inline-flex; align-items: center; gap: 4px; font-family: var(--font-sans); transition: gap .16s ease; }
.insight-more:hover { gap: 8px; }

/* bottom status bar */
.bottom-status-bar { display: flex; align-items: center; gap: 12px; border-top: 1px solid var(--border-soft); padding-top: 9px; font-size: 10.5px; color: var(--text-secondary); flex-wrap: wrap; }
.bsb-item { display: inline-flex; align-items: center; gap: 6px; }
.bsb-item[data-tone] { color: var(--tone); font-weight: 600; }
.bsb-item b { font-family: var(--font-mono); color: var(--text-primary); }
.bsb-sep { width: 1px; height: 12px; background: var(--border); }
.bsb-spacer { flex: 1; }
.bsb-muted { color: var(--text-muted); }

/* score ring (shared) */
.score-ring { position: relative; display: inline-grid; place-items: center; }
.score-ring .ring-track { stroke: #1c2637; }
.score-ring .ring-value { stroke: var(--tone); transition: stroke-dasharray .6s ease; }
.score-ring-label { position: absolute; font-family: var(--font-mono); font-weight: 700; color: var(--tone); }
.score-ring[data-tone] .ring-value { stroke: var(--tone); }

/* ============================================================ SECTION 3 · POOL */
.pool { border: 1px solid var(--border); border-radius: 12px; background: linear-gradient(180deg, #0a0e17, #080b12); padding: 14px 16px; display: flex; flex-direction: column; gap: 12px; }
.pool-header { display: flex; align-items: center; justify-content: space-between; gap: 16px; flex-wrap: wrap; }
.pool-title-wrap { display: flex; align-items: center; gap: 10px; flex-wrap: wrap; }
.pool-title { font-size: 17px; font-weight: 700; letter-spacing: .6px; }
.pool-count { font-family: var(--font-mono); font-weight: 700; font-size: 13px; color: var(--cyan); background: rgba(34,211,238,.1); border: 1px solid rgba(34,211,238,.3); padding: 1px 8px; border-radius: 6px; }
.pool-sub { width: 100%; color: var(--text-muted); font-size: 11px; }
.pool-tools { display: flex; align-items: center; gap: 8px; }
.pool-search { display: inline-flex; align-items: center; gap: 7px; background: var(--card-bg); border: 1px solid var(--border); border-radius: 7px; padding: 6px 10px; color: var(--text-muted); min-width: 230px; }
.pool-search input { background: none; border: none; outline: none; color: var(--text-primary); font-family: var(--font-sans); font-size: 12px; width: 100%; }
.pool-search:focus-within { border-color: var(--primary); box-shadow: 0 0 0 3px var(--primary-glow); }
.tool-btn { display: inline-flex; align-items: center; gap: 6px; background: var(--card-bg); border: 1px solid var(--border); border-radius: 7px; padding: 6px 11px; color: var(--text-secondary); font-size: 11.5px; font-weight: 500; cursor: pointer; font-family: var(--font-sans); transition: all .14s ease; }
.tool-btn:hover { border-color: var(--border-strong); color: var(--text-primary); background: var(--card-hover); }
.tool-btn.icon-only { padding: 6px 8px; }

.pool-summary { display: grid; grid-template-columns: repeat(5, 1fr) 1.15fr; gap: 10px; }
.summary-card { display: flex; align-items: center; gap: 10px; background: var(--card-bg); border: 1px solid var(--border); border-radius: var(--radius); padding: 10px 12px; transition: transform .16s ease, border-color .16s ease; }
.summary-card:hover { transform: translateY(-2px); border-color: color-mix(in srgb, var(--tone) 40%, var(--border)); }
.summary-icon { width: 34px; height: 34px; border-radius: 9px; display: grid; place-items: center; color: var(--tone); background: color-mix(in srgb, var(--tone) 12%, transparent); border: 1px solid color-mix(in srgb, var(--tone) 30%, transparent); flex-shrink: 0; }
.summary-body { display: flex; flex-direction: column; min-width: 0; }
.summary-label { font-size: 9px; text-transform: uppercase; letter-spacing: .5px; color: var(--text-muted); font-weight: 600; white-space: nowrap; }
.summary-value { font-size: 20px; font-weight: 700; font-family: var(--font-mono); color: var(--tone); line-height: 1.1; }
.summary-sub { font-size: 10px; color: var(--text-secondary); }
.universe-card { display: flex; align-items: center; justify-content: space-between; gap: 10px; background: var(--card-bg); border: 1px solid var(--border); border-radius: var(--radius); padding: 8px 14px; }
.universe-text { display: flex; flex-direction: column; }
.universe-pct { font-size: 22px; font-weight: 700; font-family: var(--font-mono); color: var(--positive); }
.universe-ring { position: relative; display: inline-grid; }
.universe-ring .ring-track { stroke: #1c2637; }
.universe-ring .ring-value { stroke: var(--positive); }

.pool-main { display: grid; grid-template-columns: 1fr 340px; gap: 14px; align-items: start; }
.pool-left { min-width: 0; display: flex; flex-direction: column; gap: 10px; }

/* filter bar */
.filter-bar { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; background: var(--card-bg); border: 1px solid var(--border); border-radius: var(--radius); padding: 8px 10px; }
.filter-select { display: inline-flex; flex-direction: column; gap: 2px; }
.filter-cap { font-size: 8px; letter-spacing: .6px; color: var(--text-muted); font-weight: 700; }
.filter-select select { background: var(--card-bg-2); border: 1px solid var(--border); border-radius: 6px; color: var(--text-primary); font-family: var(--font-sans); font-size: 11.5px; padding: 4px 8px; cursor: pointer; outline: none; }
.filter-select select:focus { border-color: var(--primary); }
.filter-chips { display: inline-flex; gap: 6px; flex-wrap: wrap; }
.chip { display: inline-flex; align-items: center; gap: 6px; background: var(--card-bg-2); border: 1px solid var(--border); border-radius: 20px; padding: 4px 11px; color: var(--text-secondary); font-size: 11px; font-weight: 500; cursor: pointer; transition: all .14s ease; }
.chip .chip-dot { width: 7px; height: 7px; border-radius: 50%; background: var(--tone); }
.chip:hover { border-color: color-mix(in srgb, var(--tone) 50%, var(--border)); color: var(--text-primary); }
.chip.is-active { background: color-mix(in srgb, var(--tone) 14%, transparent); border-color: var(--tone); color: var(--text-primary); }
.clear-all { margin-left: auto; background: none; border: 1px solid var(--border); border-radius: 6px; color: var(--text-muted); font-size: 10px; font-weight: 700; letter-spacing: .5px; padding: 5px 11px; cursor: pointer; transition: all .14s ease; }
.clear-all:hover { color: var(--danger); border-color: var(--danger); }

/* table */
.table-scroll { border: 1px solid var(--border); border-radius: var(--radius); overflow: auto; background: var(--card-bg); }
.opp-table { width: 100%; border-collapse: collapse; font-size: 12px; }
.opp-table thead th { position: sticky; top: 0; background: #0b111c; text-align: left; font-size: 9.5px; letter-spacing: .5px; text-transform: uppercase; color: var(--text-muted); font-weight: 700; padding: 9px 10px; border-bottom: 1px solid var(--border); white-space: nowrap; z-index: 2; }
.opp-table .th-sort { color: var(--primary); }
.opp-table tbody tr { border-bottom: 1px solid var(--border-soft); cursor: pointer; transition: background .12s ease; }
.opp-table tbody tr:hover { background: var(--card-hover); }
.opp-table tbody tr.is-selected { background: color-mix(in srgb, var(--primary) 12%, transparent); box-shadow: inset 2px 0 0 var(--primary); }
.opp-table tbody tr:focus-visible { outline: 1px solid var(--primary); outline-offset: -1px; }
.opp-table td { padding: 8px 10px; vertical-align: middle; }

.rank-cell { display: flex; align-items: center; gap: 6px; }
.row-star { background: none; border: none; color: var(--text-muted); cursor: pointer; display: grid; place-items: center; padding: 0; }
.row-star.is-on { color: var(--warning); }
.rank-num { font-family: var(--font-mono); font-weight: 700; color: var(--text-primary); }
.rank-delta { display: inline-flex; align-items: center; font-size: 9px; font-weight: 700; font-family: var(--font-mono); }
.rank-delta.up { color: var(--positive); }
.rank-delta.down { color: var(--danger); }

.sym-cell { display: flex; flex-direction: column; }
.sym-name { font-weight: 600; color: var(--text-primary); font-size: 12px; }
.sym-exch { font-size: 9.5px; color: var(--text-muted); }

.type-badge { font-size: 9px; font-weight: 700; letter-spacing: .4px; padding: 3px 7px; border-radius: 5px; white-space: nowrap; background: rgba(34,197,94,.12); color: var(--positive); border: 1px solid rgba(34,197,94,.28); }
.type-badge[data-type='INDEX OPTION'] { background: rgba(176,107,255,.12); color: var(--accent); border-color: rgba(176,107,255,.3); }
.type-badge[data-type='STOCK OPTION'] { background: rgba(59,130,246,.12); color: var(--primary); border-color: rgba(59,130,246,.3); }
.type-badge[data-type='FUTURE'] { background: rgba(245,165,36,.12); color: var(--warning); border-color: rgba(245,165,36,.3); }

.dir-badge { display: inline-flex; align-items: center; gap: 3px; font-size: 10px; font-weight: 700; letter-spacing: .5px; padding: 3px 9px; border-radius: 6px; }
.dir-badge.sm { padding: 2px 7px; font-size: 9.5px; }
.dir-badge.is-buy { background: rgba(34,197,94,.14); color: var(--positive); border: 1px solid rgba(34,197,94,.3); }
.dir-badge.is-sell { background: rgba(242,85,90,.14); color: var(--danger); border: 1px solid rgba(242,85,90,.3); }

.strat-cell { display: flex; flex-direction: column; }
.strat-name { color: var(--text-primary); font-weight: 500; }
.strat-kind { font-size: 9.5px; color: var(--text-muted); }

.prob-cell { display: flex; flex-direction: column; gap: 2px; min-width: 72px; }
.prob-pct { font-family: var(--font-mono); font-weight: 600; }
.prob-bar { height: 4px; border-radius: 4px; background: #182130; overflow: hidden; }
.prob-fill { display: block; height: 100%; border-radius: 4px; background: var(--tone); }
.prob-label { font-size: 9px; color: var(--text-muted); }
.ev-val { font-family: var(--font-mono); font-weight: 700; color: var(--positive); }
.cap-cell { display: flex; flex-direction: column; }
.cap-cell span:first-child { font-family: var(--font-mono); font-weight: 600; }
.cap-qty { font-size: 9.5px; color: var(--text-muted); }

.status-badge { font-size: 9px; font-weight: 700; letter-spacing: .4px; padding: 3px 8px; border-radius: 5px; white-space: nowrap; }
.status-badge[data-status='ALLOCATED'] { background: rgba(34,197,94,.14); color: var(--positive); border: 1px solid rgba(34,197,94,.3); }
.status-badge[data-status='RISK APPROVED'] { background: rgba(59,130,246,.14); color: var(--primary); border: 1px solid rgba(59,130,246,.3); }
.status-badge[data-status='WAITING CAPITAL'] { background: rgba(245,165,36,.14); color: var(--warning); border: 1px solid rgba(245,165,36,.3); }
.status-badge[data-status='WATCHLIST'] { background: rgba(107,118,136,.14); color: var(--text-secondary); border: 1px solid rgba(107,118,136,.3); }

.upd-cell { display: flex; flex-direction: column; }
.upd-cell .mono { font-size: 11px; }
.upd-ago { font-size: 9px; color: var(--text-muted); }
.row-chevron { background: none; border: none; color: var(--text-muted); cursor: pointer; display: grid; place-items: center; }
.opp-table tbody tr:hover .row-chevron { color: var(--primary); }

.pool-footer { display: flex; align-items: center; justify-content: space-between; gap: 12px; font-size: 11px; color: var(--text-muted); flex-wrap: wrap; }
.pager { display: inline-flex; align-items: center; gap: 5px; }
.pg-btn { width: 26px; height: 26px; display: grid; place-items: center; background: var(--card-bg); border: 1px solid var(--border); border-radius: 6px; color: var(--text-secondary); cursor: pointer; }
.pg-btn:hover { border-color: var(--border-strong); color: var(--text-primary); }
.pg-num { min-width: 26px; height: 26px; display: inline-grid; place-items: center; border-radius: 6px; font-family: var(--font-mono); }
.pg-num.is-active { background: var(--primary); color: #fff; }
.rows-per-page { display: inline-flex; align-items: center; gap: 6px; }
.rows-per-page select { background: var(--card-bg-2); border: 1px solid var(--border); border-radius: 6px; color: var(--text-primary); padding: 3px 6px; font-family: var(--font-sans); }

/* ============================================================ DETAILS DRAWER */
.details-drawer { border: 1px solid var(--border-strong); border-radius: 10px; background: linear-gradient(180deg, #0c1220, #090d15); display: flex; flex-direction: column; overflow: hidden; box-shadow: 0 12px 34px rgba(0,0,0,.4); position: sticky; top: 56px; }
.drawer-head { display: flex; align-items: center; gap: 8px; padding: 11px 12px; border-bottom: 1px solid var(--border); }
.drawer-star { background: none; border: none; color: var(--warning); cursor: pointer; }
.drawer-title { display: flex; flex-direction: column; margin-right: auto; }
.drawer-symbol { font-weight: 700; font-size: 15px; }
.drawer-meta { font-size: 9.5px; color: var(--text-muted); letter-spacing: .3px; }
.drawer-close { background: none; border: none; color: var(--text-muted); cursor: pointer; }
.drawer-close:hover { color: var(--danger); }
.drawer-tabs { display: flex; gap: 2px; padding: 0 8px; border-bottom: 1px solid var(--border); }
.drawer-tab { background: none; border: none; color: var(--text-muted); font-size: 10px; font-weight: 700; letter-spacing: .5px; padding: 8px 8px; cursor: pointer; border-bottom: 2px solid transparent; font-family: var(--font-sans); }
.drawer-tab.is-active { color: var(--primary); border-bottom-color: var(--primary); }
.drawer-tab:hover { color: var(--text-secondary); }
.drawer-body { padding: 12px; display: flex; flex-direction: column; gap: 12px; overflow: auto; }
.drawer-grid { display: grid; grid-template-columns: 1fr; gap: 12px; }
.drawer-eyebrow { font-size: 9.5px; letter-spacing: .6px; text-transform: uppercase; color: var(--text-muted); font-weight: 700; margin-bottom: 7px; }

.factor-list { list-style: none; display: flex; flex-direction: column; gap: 6px; }
.factor-row { display: grid; grid-template-columns: 74px 1fr auto; align-items: center; gap: 8px; font-size: 10.5px; }
.factor-label { color: var(--text-secondary); }
.factor-bar { height: 5px; border-radius: 4px; background: #182130; overflow: hidden; }
.factor-fill { display: block; height: 100%; border-radius: 4px; background: var(--tone); animation: grow-w .8s ease both; }
.factor-val { font-family: var(--font-mono); color: var(--text-secondary); font-size: 9.5px; }
.overall-score { display: flex; align-items: center; justify-content: space-between; margin-top: 9px; padding-top: 9px; border-top: 1px solid var(--border-soft); font-size: 11px; color: var(--text-secondary); }
.overall-score b { font-family: var(--font-mono); font-size: 22px; color: var(--tone); }
.overall-score small { font-size: 11px; color: var(--text-muted); }

.context-mini { display: flex; flex-direction: column; gap: 6px; }
.context-mini > div { display: flex; justify-content: space-between; font-size: 10.5px; }
.context-mini dt { color: var(--text-secondary); }
.context-mini dd { font-weight: 700; color: var(--tone); font-size: 10px; }

.chart-block { border-top: 1px solid var(--border-soft); padding-top: 10px; }
.chart-head { display: flex; align-items: center; justify-content: space-between; margin-bottom: 6px; }
.chart-legend { font-size: 9px; color: var(--text-muted); display: inline-flex; align-items: center; gap: 5px; }
.chart-legend .lg { width: 10px; height: 2px; display: inline-block; border-radius: 2px; }
.chart-legend .lg-a { background: var(--primary); }
.chart-legend .lg-b { background: var(--accent); margin-left: 4px; }
.candle-chart { background: #0a0f18; border-radius: 6px; }
.candle-chart .candle-up rect, .candle-chart .candle-up line { fill: var(--positive); stroke: var(--positive); }
.candle-chart .candle-down rect, .candle-chart .candle-down line { fill: var(--danger); stroke: var(--danger); }
.candle-chart .ema-line { stroke: var(--primary); opacity: .9; }

.level-list { list-style: none; display: grid; grid-template-columns: 1fr 1fr; gap: 6px; }
.level-item { display: flex; align-items: center; gap: 6px; font-size: 10.5px; }
.level-dot { width: 7px; height: 7px; border-radius: 50%; background: var(--tone); flex-shrink: 0; }
.level-label { color: var(--text-secondary); }
.level-val { margin-left: auto; font-family: var(--font-mono); font-weight: 600; color: var(--text-primary); }

.drawer-actions { display: grid; grid-template-columns: 1fr 1fr; gap: 8px; padding: 10px 12px; border-top: 1px solid var(--border); }
.btn { border: none; border-radius: 7px; padding: 9px 12px; font-size: 11px; font-weight: 700; letter-spacing: .5px; cursor: pointer; font-family: var(--font-sans); transition: all .14s ease; }
.btn-ghost { background: var(--card-bg-2); border: 1px solid var(--border-strong); color: var(--primary); }
.btn-ghost:hover { background: var(--card-hover); }
.btn-primary { background: linear-gradient(135deg, var(--positive), #16a34a); color: #04140a; }
.btn-primary:hover { filter: brightness(1.08); box-shadow: 0 6px 18px var(--positive-glow); }

/* ============================================================ RESPONSIVE */
@media (max-width: 1600px) {
  .kpi-value { font-size: 19px; }
  .stat-value, .summary-value { font-size: 18px; }
}
@media (max-width: 1440px) {
  .hero-top { grid-template-columns: 270px 1fr 220px; }
  .pool-main { grid-template-columns: 1fr 310px; }
}
@media (max-width: 1366px) {
  .kpi-value { font-size: 17px; }
  .stage-node { width: 40px; height: 40px; }
}
@media (max-width: 1200px) {
  .kpi-row { grid-template-columns: repeat(4, 1fr); }
  .stats-row { grid-template-columns: repeat(4, 1fr); }
  .hero-top { grid-template-columns: 1fr; }
  .hero-bottom { grid-template-columns: repeat(2, 1fr); }
  .pool-summary { grid-template-columns: repeat(3, 1fr); }
  .pool-main { grid-template-columns: 1fr; }
  .details-drawer { position: static; }
}
@media (max-width: 768px) {
  .kpi-row, .stats-row { grid-template-columns: repeat(2, 1fr); }
  .hero-bottom, .pool-summary { grid-template-columns: 1fr; }
  .pipeline { flex-wrap: wrap; gap: 10px; }
  .pipeline-arrow { display: none; }
  .brand-tag { display: none; }
}

/* ============================================================ A11Y */
:focus-visible { outline: 2px solid var(--primary); outline-offset: 2px; }
@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after { animation-duration: .001ms !important; animation-iteration-count: 1 !important; transition-duration: .001ms !important; }
}


--------------------------------------------------------------------------------------------------------------------

Dashboard/assets/images/README.m

# Dashboard assets

Place Dashboard-specific images/icons here. Phase-1 uses inline SVG and Lucide icons; no raster assets required yet.


-----------------------------------------------------------------------------------------------------------

package.json

 "scripts": {
    "start": "vite",
    "build": "tsc -b && vite build",
    "preview": "vite preview",
    "lint": "eslint src --ext .ts,.tsx",
    "test": "vitest run"
  },