import { useMemo } from 'react'
import type {
  DashboardData,
  DashboardLoadingStates,
  KpiCardData,
  ContextRow,
  PipelineStage,
  StatCardData,
  HealthChannel,
  AiInsight,
  OppSummaryCard,
  Opportunity,
  OpportunityDetail,
  Tone,
} from '../types/dashboard.types'
import { useOpportunityList, useOpportunitySummary } from '../widgets/OpportunityPool/useOpportunitySummary'
import { usePortfolioCapital, useDashboardHeader } from '../widgets/CapitalStatus/useCapitalStatus'
import { useMarketRegime, useCurrentDecision } from '../widgets/TradingObjective/useTradingObjective'
import { useMonitoringRuntime, usePlatformHealth } from '../widgets/RealTimeHealth/useMonitoringHealth'
import { usePortfolioInsights } from '../widgets/AIInsights/useInsights'
import { useScannerStatus, useScannerCandidates } from '../widgets/StatsRow/useScannerStatus'

const NA = 'N/A'

const fmt = (v: number | null | undefined, digits = 0): string =>
  v == null || Number.isNaN(v) ? NA : v.toLocaleString('en-IN', { maximumFractionDigits: digits })

const inr = (v: number | null | undefined): string =>
  v == null || Number.isNaN(v) ? NA : `₹${v.toLocaleString('en-IN', { maximumFractionDigits: 0 })}`

const scoreTone = (s: number | null | undefined): Tone => {
  if (s == null) return 'muted'
  return s >= 90 ? 'positive' : s >= 80 ? 'primary' : s >= 70 ? 'warning' : 'danger'
}

const probLabel = (p: number | null | undefined): string => {
  if (p == null) return NA
  return p >= 90 ? 'Very High' : p >= 80 ? 'High' : p >= 70 ? 'Med' : 'Low'
}

const statusTone = (status: string | null | undefined): Tone => {
  const s = (status ?? '').toUpperCase()
  if (s.includes('ALLOCATED') || s === 'LIVE' || s === 'OPEN') return 'positive'
  if (s.includes('RISK') || s.includes('APPROVED')) return 'primary'
  if (s.includes('WAITING') || s.includes('PENDING') || s.includes('WARNING')) return 'warning'
  if (s.includes('WATCH') || s.includes('DEGRADED')) return 'muted'
  if (s.includes('DOWN') || s.includes('REJECT')) return 'danger'
  return 'muted'
}

const healthState = (status: string | null | undefined): 'LIVE' | 'DEGRADED' | 'DOWN' => {
  const s = (status ?? '').toLowerCase()
  if (s === 'healthy' || s === 'live' || s === 'up' || s === 'ok' || s === 'running') return 'LIVE'
  if (s === 'warning' || s === 'degraded') return 'DEGRADED'
  return 'DOWN'
}

export function useDashboard(): {
  data: DashboardData
  loading: DashboardLoadingStates
} {
  const summary = useOpportunitySummary()
  const list = useOpportunityList()
  const capital = usePortfolioCapital()
  const header = useDashboardHeader()
  const regime = useMarketRegime()
  const decision = useCurrentDecision()
  const runtime = useMonitoringRuntime()
  const health = usePlatformHealth()
  const insights = usePortfolioInsights()
  const scanner = useScannerStatus()
  const candidates = useScannerCandidates()

  const data = useMemo<DashboardData>(() => {
    const s = summary.data
    const oppList = Array.isArray(list.data) ? list.data : []
    const cap = capital.data
    const hdr = header.data
    const reg = regime.data
    const dec = decision.data
    const hth = health.data
    const rtm = runtime.data
    const ins = insights.data

    // ---- KPIs ----
    const kpis: KpiCardData[] = [
      { id: 'total', label: 'Total Opportunities', value: fmt(s?.totalOpportunities), sub: 'Active in Pool', icon: 'layers', tone: 'primary' },
      { id: 'tradable', label: 'Tradable', value: fmt(s?.tradable), sub: 'Ready for Allocation', icon: 'target', tone: 'positive' },
      { id: 'watchlist', label: 'Watchlist', value: fmt(s?.watchlist), sub: 'High Quality', icon: 'star', tone: 'warning' },
      { id: 'confidence', label: 'Avg Confidence', value: s?.averageConfidence != null ? `${s.averageConfidence}%` : NA, sub: 'Across Opportunities', icon: 'shield-check', tone: 'primary' },
      { id: 'ev', label: 'Avg EV', value: s?.averageEV != null ? `${s.averageEV}R` : NA, sub: 'Expected Value', icon: 'bar-chart-3', tone: 'accent' },
      { id: 'bias', label: 'Market Bias', value: s?.marketBias ?? NA, sub: 'Trending Regime', icon: 'trending-up', tone: 'positive' },
      { id: 'strategies', label: 'Active Strategies', value: Array.isArray(s?.activeStrategies) && s!.activeStrategies.length > 0 ? fmt(s!.activeStrategies.length) : NA, sub: 'Running Now', icon: 'brain', tone: 'primary' },
    ]

    // ---- Context ----
    const context: ContextRow[] = [
      { label: 'Trading Mode', value: dec?.status ?? NA, tone: statusTone(dec?.status), badge: true },
      { label: 'Market Status', value: hdr?.marketStatus ?? NA, tone: statusTone(hdr?.marketStatus) },
      { label: 'Market Regime', value: reg?.regime ?? reg?.regimeName ?? NA, tone: 'positive' },
      { label: 'Volatility Regime', value: reg?.volatility ?? NA, tone: 'warning' },
      { label: 'Risk Appetite', value: reg?.riskAppetite ?? NA, tone: 'warning' },
    ]

    // ---- Pipeline ----
    const rawPipeline = Array.isArray(dec?.pipeline) ? dec!.pipeline : []
    const pipeline: PipelineStage[] = rawPipeline.map((st, idx) => {
      const label =
        typeof st === 'string' ? st : (st as { name?: string; step?: string; label?: string }).name ||
        (st as { name?: string; step?: string; label?: string }).step ||
        (st as { name?: string; step?: string; label?: string }).label || `Stage ${idx + 1}`
      const status = typeof st === 'string' ? 'RUNNING' : (st as { status?: string }).status || 'RUNNING'
      const done = status === 'COMPLETE' || status === 'PASS' || status === 'DONE'
      return {
        id: `stg-${idx}`,
        title: label.toUpperCase(),
        icon: 'activity',
        action: done ? 'Done' : status,
        count: done ? '✓' : '·',
        unit: '',
        tone: done ? 'positive' : 'warning' as Tone,
        done,
      }
    })

    // ---- Objectives (static strategy objectives — not fabricated data) ----
    const objectives: string[] = [
      'Maximize risk-adjusted returns',
      'Preserve capital & control drawdown',
      'Allocate capital efficiently',
      'Trade only high probability setups',
      'Learn and improve continuously',
    ]

    // ---- Stats ----
    const candidateCount = Array.isArray(candidates.data?.candidates) ? candidates.data!.candidates.length : null
    const stats: StatCardData[] = [
      { id: 's1', label: 'Symbols Scanned', window: '30M', value: fmt(scanner.data?.scannedCount), tone: 'positive', spark: [] },
      { id: 's2', label: 'Candidates Found', window: '30M', value: fmt(candidateCount), tone: 'primary', spark: [] },
      { id: 's3', label: 'AI Evaluated', window: '30M', value: fmt(scanner.data?.predictionCount), tone: 'accent', spark: [] },
      { id: 's4', label: 'Opportunities in Pool', window: '', value: fmt(s?.totalOpportunities), tone: 'warning', spark: [] },
      { id: 's5', label: 'Tradable', window: '', value: fmt(s?.tradable), tone: 'positive', spark: [] },
      { id: 's6', label: 'Orders Pending', window: '', value: NA, tone: 'danger', spark: [] },
      { id: 's7', label: 'Open Positions', window: '', value: NA, tone: 'accent', spark: [] },
    ]

    // ---- Capital ----
    const capitalData = {
      available: inr(cap?.availableCapital),
      allocated: inr(cap?.usedMargin),
      reserved: inr(cap?.reservedMargin),
      riskBudgetUsedPct:
        cap?.usedMargin != null && cap?.totalCapital != null && cap.totalCapital > 0
          ? Math.round((cap.usedMargin / cap.totalCapital) * 100)
          : 0,
    }

    // ---- Health ----
    const healthChannels: HealthChannel[] = [
      { id: 'feed', label: 'Market Data Feed', state: healthState(hth?.feed?.status), latencyMs: rtm?.resources?.memoryUsageMb ?? 0 },
      { id: 'bus', label: 'Event Bus', state: healthState(hth?.eventBus?.status), latencyMs: 0 },
      { id: 'ai', label: 'AI Models', state: healthState(hth?.learning?.status), latencyMs: 0 },
      { id: 'broker', label: 'Broker Connection', state: healthState(hth?.broker?.status), latencyMs: rtm?.resources?.openConnections ?? 0 },
    ]

    // ---- Session ----
    const session = {
      marketStatus: hdr?.marketStatus ?? NA,
      sessionTime: hdr?.currentTime ?? NA,
      timeToClose: NA,
      lastUpdated: hdr?.quoteTimestamp ?? NA,
    }

    // ---- Insights ----
    const insightTexts = [ins?.summary, ins?.recommendation, ins?.bias]
      .map((t) => (t && t.trim() ? t.trim() : null))
      .filter((t): t is string => t !== null)
    const aiInsights: AiInsight[] = insightTexts.length
      ? insightTexts.map((txt, i) => ({ id: `i${i}`, text: txt, tone: i === 0 ? 'positive' : i === 1 ? 'primary' : 'accent' as Tone }))
      : [{ id: 'i0', text: 'No insights available yet', tone: 'muted' }]

    // ---- Pool ----
    const poolSummary: OppSummaryCard[] = [
      { id: 'p1', label: 'Total Opportunities', value: fmt(s?.totalOpportunities), sub: 'In Pool', icon: 'layers', tone: 'primary' },
      { id: 'p2', label: 'Tradable', value: fmt(s?.tradable), sub: 'Risk Approved', icon: 'shield-check', tone: 'positive' },
      { id: 'p3', label: 'Allocated', value: NA, sub: 'Capital Reserved', icon: 'pie-chart', tone: 'accent' },
      { id: 'p4', label: 'Orders Pending', value: NA, sub: 'Awaiting Execution', icon: 'clock', tone: 'warning' },
      { id: 'p5', label: 'Scanners Active', value: scanner.data?.running ? '1' : NA, sub: 'Running', icon: 'radar', tone: 'primary' },
    ]

    const opportunities: Opportunity[] = oppList.map((o, idx) => ({
      id: o.id ?? `opp-${idx}`,
      rank: o.rank ?? idx + 1,
      rankDelta: 0,
      symbol: o.symbol ?? NA,
      exchange: o.instrument ?? NA,
      starred: !!o.pinned,
      assetType: o.instrument ?? 'STOCK',
      direction: o.direction ?? NA,
      strategy: o.strategy ?? NA,
      strategyKind: o.action ?? NA,
      score: o.brainScore ?? 0,
      probability: o.probability ?? 0,
      probabilityLabel: probLabel(o.probability),
      ev: o.expectedValue ?? 0,
      capitalReq: o.entry != null ? inr(o.entry) : NA,
      qty: o.entry != null ? `${o.entry}` : NA,
      status: o.action ?? NA,
      updated: o.lastEvaluated ?? NA,
      updatedAgo: NA,
    }))

    const selected = opportunities[0]
    const rawSelected = oppList[0]
    const selectedDetail: OpportunityDetail = {
      symbol: selected?.symbol ?? NA,
      exchange: selected?.exchange ?? NA,
      assetType: selected?.assetType ?? NA,
      direction: selected?.direction ?? NA,
      score: selected?.score ?? 0,
      factors: [
        { label: 'Probability', value: selected?.probability ?? 0 },
        { label: 'Brain Score', value: selected?.score ?? 0 },
        { label: 'Confidence', value: selected?.probability ?? 0 },
      ],
      overall: selected?.score ?? 0,
      context: {
        regime: reg?.regime ?? reg?.regimeName ?? NA,
        volatility: reg?.volatility ?? NA,
        volume: NA,
        breadth: NA,
        sentiment: s?.marketBias ?? NA,
      },
      candles: [],
      levels: [
        { label: 'Entry', value: rawSelected?.entry != null ? inr(rawSelected.entry) : NA, tone: 'primary' },
        { label: 'Stop Loss', value: rawSelected?.stopLoss != null ? inr(rawSelected.stopLoss) : NA, tone: 'warning' },
        { label: 'Target 1', value: rawSelected?.target1 != null ? inr(rawSelected.target1) : NA, tone: 'positive' },
        { label: 'Target 2', value: rawSelected?.target2 != null ? inr(rawSelected.target2) : NA, tone: 'positive' },
      ],
    }

    return {
      kpis,
      context,
      pipeline,
      objectives,
      stats,
      capital: capitalData,
      health: healthChannels,
      session,
      insights: aiInsights,
      pool: {
        summary: poolSummary,
        universeCoveragePct: scanner.data?.scannedCount != null ? 100 : 0,
        universeScanned: scanner.data?.scannedCount ?? 0,
        universeTotal: scanner.data?.scannedCount ?? 0,
        opportunities,
        selectedDetail,
      },
    }
  }, [summary.data, list.data, capital.data, header.data, regime.data, decision.data, health.data, runtime.data, insights.data, scanner.data, candidates.data])

  const loading: DashboardLoadingStates = {
    kpisLoading: summary.isLoading,
    capitalLoading: capital.isLoading,
    sessionLoading: header.isLoading,
    objectiveLoading: decision.isLoading,
    statsLoading: scanner.isLoading,
    healthLoading: health.isLoading,
    insightsLoading: insights.isLoading,
    poolLoading: list.isLoading,
  }

  return { data, loading }
}
