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
  score: number
  probability: number
  probabilityLabel: string
  ev: number
  capitalReq: string
  qty: string
  status: string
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

export interface OpportunityDetail {
  symbol: string
  exchange: string
  assetType: string
  direction: string
  score: number
  factors: ScoreFactor[]
  overall: number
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
