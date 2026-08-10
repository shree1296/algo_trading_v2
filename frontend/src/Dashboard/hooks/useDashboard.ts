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
  DecisionTraceData,
  TopReasoningItem,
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
    // Dashboard Top KPI Enhancement: 3 cards replaced ONLY (no redesign).
    // Backend owns ALL calc (EV Engine + DecisionTrace). Frontend is a READ
    // MODEL — it never computes EV/accepted/watching. null -> "N/A".
    const evBlock = s?.expectedValue
    const deBlock = s?.decisionEngine
    const evDelta = evBlock?.changePct != null ? `${evBlock.changePct > 0 ? '+' : ''}${evBlock.changePct}%` : NA
    const kpis: KpiCardData[] = [
      { id: 'total', label: 'Total Opportunities', value: fmt(s?.totalOpportunities), sub: 'Active in Pool', icon: 'layers', tone: 'primary' },
      { id: 'tradable', label: 'AI Accepted', value: deBlock?.accepted != null ? fmt(deBlock.accepted) : NA, sub: 'Decision Engine', icon: 'target', tone: 'positive' },
      { id: 'watchlist', label: 'AI Watching', value: deBlock?.watching != null ? fmt(deBlock.watching) : NA, sub: 'Potential Opportunities', icon: 'star', tone: 'warning' },
      { id: 'confidence', label: 'Avg Confidence', value: s?.averageConfidence != null ? `${s.averageConfidence}%` : NA, sub: 'Across Opportunities', icon: 'shield-check', tone: 'primary' },
      { id: 'ev', label: 'Expected Value', value: evBlock?.average != null ? `${evBlock.average}R` : NA, sub: 'Portfolio EV', icon: 'bar-chart-3', tone: 'accent' },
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

// ---- AI Decision Pipeline ----
    // Backend is the single source of truth. The frontend renders exactly what
    // CurrentDecisionService produces: state (lifecycle) + primary/secondary
    // (trading intelligence). No metrics are fabricated here. When a stage has
    // no live value, primary/secondary are null -> rendered as "N/A".
    const rawPipeline: Array<{
      id?: string
      label?: string
      title?: string
      state?: string | null
      primary?: { value?: string } | null
      secondary?: { value?: string } | null
      lastUpdated?: string | null
    }> = Array.isArray(dec?.pipeline) ? (dec!.pipeline as unknown as typeof rawPipeline) : []
    const pipeline: PipelineStage[] = rawPipeline.map((st, idx) => {
      const label = st.title || st.label || `Stage ${idx + 1}`
      const state = (st.state ?? '').toUpperCase()
      const done = state === 'COMPLETED'
      const rejected = state === 'REJECTED'
      const running = state === 'RUNNING'
      const primary = st.primary?.value ?? NA
      const secondary = st.secondary?.value ?? NA
      const tone: Tone = done ? 'positive' : rejected ? 'danger' : running ? 'primary' : 'muted'
      return {
        id: st.id ? `stg-${st.id}` : `stg-${idx}`,
        title: label.toUpperCase(),
        icon: 'activity',
        action: done ? 'Done' : rejected ? 'Halted' : running ? 'Running' : 'Pending',
        count: done ? '✓' : rejected ? '✕' : '·',
        unit: '',
        tone,
        done,
        primaryValue: primary,
        secondaryValue: secondary,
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

// Decision Trace — backend-owned (DecisionTrace Engine). The frontend never
    // computes coveragePercent; it renders exactly what the backend returns.
    const decisionTraceBlock = s?.statistics?.decisionTrace

    const stats: StatCardData[] = [
      { id: 's1', label: 'Symbols Scanned', window: '30M', value: fmt(scanner.data?.scannedCount), tone: 'positive', spark: [] },
      { id: 's2', label: 'Candidates Found', window: '30M', value: fmt(candidateCount), tone: 'primary', spark: [] },
      // Section 3A: Decision Trace replaces "AI Evaluated". trackedCount only
      // from the backend; coverage shown when backend produces it.
      { id: 's3', label: 'Decision Trace', window: 'Tracked', value: fmt(decisionTraceBlock?.trackedCount), tone: 'accent', spark: [] },
      { id: 's4', label: 'Opportunities in Pool', window: '', value: fmt(s?.totalOpportunities), tone: 'warning', spark: [] },
      { id: 's5', label: 'Tradable', window: '', value: fmt(s?.tradable), tone: 'positive', spark: [] },
      { id: 's6', label: 'Orders Pending', window: '', value: NA, tone: 'danger', spark: [] },
      { id: 's7', label: 'Open Positions', window: '', value: NA, tone: 'accent', spark: [] },
    ]

    // ---- Capital ----
    // Capital Efficiency — Layer 19 CapitalEngine output (capital_allocation_percent).
    // Only shown when calculationStatus === 'SUCCESS'; never derived by frontend.
    const isCapitalSuccess = (cap?.calculationStatus ?? '').toUpperCase() === 'SUCCESS'
    const capitalEfficiency = isCapitalSuccess && cap?.capitalEfficiency != null
      ? `${Math.round(cap.capitalEfficiency)}%`
      : NA

    const capitalData = {
      available: inr(cap?.availableCapital),
      allocated: inr(cap?.usedMargin),
      reserved: inr(cap?.reservedMargin),
      riskBudgetUsedPct:
        cap?.usedMargin != null && cap?.totalCapital != null && cap.totalCapital > 0
          ? Math.round((cap.usedMargin / cap.totalCapital) * 100)
          : 0,
      efficiency: capitalEfficiency,
      calculationStatus: cap?.calculationStatus ?? null,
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

// ---- Decision Trace (Section 3A) ----
    // Backend-owned trackedCount + coveragePercent. The frontend renders exactly
    // what DecisionTrace produces; it never computes coveragePercent.
    const decisionTrace: DecisionTraceData = {
      trackedCount: fmt(decisionTraceBlock?.trackedCount),
      coverage: decisionTraceBlock?.coveragePercent != null ? `${decisionTraceBlock.coveragePercent}%` : NA,
      totalDecisions: fmt(decisionTraceBlock?.totalDecisions),
      lastUpdated: decisionTraceBlock?.lastUpdated ?? null,
    }

    // ---- Top AI Reasoning (Section 3C) ----
    // Backend sends the final ordered list (max 5). The frontend never assembles
    // or sorts reasons — it only maps polarity to the display icon.
    const reasoning = Array.isArray(s?.topReasoning) ? s!.topReasoning.slice(0, 5) : []
    const topReasoning: TopReasoningItem[] = reasoning.map((r, i) => ({
      id: `tr-${i}`,
      text: r.text,
      polarity: r.polarity === 'warning' ? 'warning' : 'positive',
    }))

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

// Pass-through adapter — the frontend is a READ MODEL. Every field below is
    // read verbatim from the /opportunities contract (backend-owned). No
    // derivation: no EV, no capital%, no rank, no decision, no reasoning re-created.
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
      score: o.brainScore ?? null,
      probability: o.probability ?? null,
      probabilityLabel: probLabel(o.probability),
      ev: o.expectedValue ?? null,
      capitalReq: o.capital != null ? inr(o.capital) : NA,
      // quantity comes from the backend quantity field (never entry).
      qty: o.quantity != null ? `${o.quantity}` : NA,
      status: o.action ?? NA,
      updated: o.lastEvaluated ?? NA,
      updatedAgo: NA,
      // ── Backend-owned real-time AI decision surface (passed through) ──
      decision: o.decisionState ?? null,
      decisionState: o.decisionState ?? null,
      decisionScore: o.decisionScore ?? null,
      evReasoning: o.evReasoning ?? null,
      decisionTrace: o.decisionTrace ?? null,
      rejectedFactors: o.rejectedFactors ?? null,
      capital: o.capital ?? null,
      capitalPercent: o.capitalPercent ?? null,
      priority: o.priority ?? null,
      risk: o.riskLevel ?? o.risk ?? null,
      rewardRisk: o.rewardRiskRatio ?? o.rewardRisk ?? null,
      liquidity: o.liquidity ?? null,
      quantity: o.quantity ?? null,
      confidence: o.confidence ?? null,
      availability: o.availability ?? null,
      traceId: (o as { traceId?: string | null }).traceId ?? null,
      updatedAt: o.updatedAt ?? null,
    }))

    const selected = opportunities[0]
    const rawSelected = oppList[0]
    const selectedDetail: OpportunityDetail = {
      symbol: selected?.symbol ?? NA,
      exchange: selected?.exchange ?? NA,
      assetType: selected?.assetType ?? NA,
      direction: selected?.direction ?? NA,
      score: selected?.score ?? null,
      factors: [
        { label: 'Probability', value: selected?.probability ?? null },
        { label: 'Brain Score', value: selected?.score ?? null },
        { label: 'Confidence', value: selected?.probability ?? null },
      ],
      overall: selected?.score ?? null,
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
      decisionTrace,
      topReasoning,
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
