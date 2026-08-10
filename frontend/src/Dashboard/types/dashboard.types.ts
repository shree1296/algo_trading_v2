// Dashboard domain types — aggregated from existing backend widget hooks.
// No hardcoded/mock values. Every field is derived from backend responses.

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
  /** backend-owned primary metric; 'N/A' when the layer produced no value */
  primaryValue: string
  /** backend-owned supporting metric; 'N/A' when unavailable */
  secondaryValue: string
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
  available: string
  allocated: string
  reserved: string
  riskBudgetUsedPct: number
  /**
   * Capital Efficiency — Layer 19 CapitalEngine output. Backend-owned; only
   * present when calculationStatus === 'SUCCESS'. Frontend never derives it.
   */
  efficiency: string
  calculationStatus: string | null
}

export interface DecisionTraceData {
  /** backend-owned tracked decision count; null -> 'N/A' */
  trackedCount: string
  /** backend-owned coverage percent; frontend never computes it */
  coverage: string
  /** backend-owned total decisions count; null -> 'N/A' */
  totalDecisions: string
  lastUpdated: string | null
}

/** Top AI Reasoning — backend-owned final ordered reason (max 5). */
export interface TopReasoningItem {
  id: string
  text: string
  polarity: 'positive' | 'warning'
}

export interface HealthChannel {
  id: string
  label: string
  state: 'LIVE' | 'DEGRADED' | 'DOWN'
  latencyMs: number
}

export interface SessionData {
  marketStatus: string
  sessionTime: string
  timeToClose: string
  lastUpdated: string
}

export interface AiInsight {
  id: string
  text: string
  tone: Tone
}

/**
 * DecisionTrace — immutable, backend-owned audit record emitted once by the
 * EV Engine (Layer 19). Mirrors the backend `DecisionTrace.to_dict()` shape
 * EXACTLY. The frontend displays it verbatim and NEVER reconstructs it.
 */
export interface OpportunityDecisionTrace {
  probability: number | null
  expectedValue?: number | null
  riskScore?: number | null
  capitalScore?: number | null
  allocationRank?: number | null
  rejectionReason?: string | null
  selectedFeatures?: string[]
  modelVersion?: string
  timestamp?: number
}

export interface Opportunity {
  id: string
  rank: number
  rankDelta: number
  symbol: string
  exchange: string
  starred: boolean
  assetType: string
  direction: string
  strategy: string
  strategyKind: string
  score: number | null
  probability: number | null
  probabilityLabel: string
  ev: number | null
  capitalReq: string
  qty: string
  status: string
  updated: string
  updatedAgo: string

  // ── Backend-owned real-time AI decision surface (passed through) ──
  // These are all read directly from the /opportunities contract. The frontend
  // is a READ MODEL only — it never derives or re-calculates any of them.
  decision?: string | null
  decisionState?: string | null
  decisionScore?: number | null
  evReasoning?: string | null
  decisionTrace?: OpportunityDecisionTrace | null
  rejectedFactors?: string[] | null
  capital?: number | null
  capitalPercent?: number | null
  priority?: number | null
  risk?: number | string | null
  rewardRisk?: number | null
  liquidity?: number | null
  quantity?: number | null
  confidence?: number | null
  availability?: string | null
  traceId?: string | null
  updatedAt?: string | null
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
  value: number | null
}

export interface OpportunityDetail {
  symbol: string
  exchange: string
  assetType: string
  direction: string
  score: number | null
  factors: ScoreFactor[]
  overall: number | null
  context: { regime: string; volatility: string; volume: string; breadth: string; sentiment: string }
  candles: { o: number; h: number; l: number; c: number }[]
  levels: { label: string; value: string; tone: Tone }[]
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
  /** backend-owned Decision Trace (Section 3A) */
  decisionTrace: DecisionTraceData
  /** backend-owned Top AI Reasoning (Section 3C), max 5, backend order */
  topReasoning: TopReasoningItem[]
  pool: {
    summary: OppSummaryCard[]
    universeCoveragePct: number
    universeScanned: number
    universeTotal: number
    opportunities: Opportunity[]
    selectedDetail: OpportunityDetail
  }
}

export interface DashboardLoadingStates {
  kpisLoading: boolean
  capitalLoading: boolean
  sessionLoading: boolean
  objectiveLoading: boolean
  statsLoading: boolean
  healthLoading: boolean
  insightsLoading: boolean
  poolLoading: boolean
}
