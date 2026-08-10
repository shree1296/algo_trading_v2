/**
 * Opportunity widget types — maps to GET /api/v1/opportunities/summary
 * (map_summary) and GET /api/v1/opportunities (map_opportunity_list).
 */

export interface ExpectedValueBlock {
  average: number | null;
  portfolio: number | null;
  changePct: number | null;
  status: string;
}

export interface DecisionEngineBlock {
  accepted: number | null;
  watching: number | null;
  waiting: number | null;
  rejected: number | null;
  status: string;
}

/**
 * DecisionTrace — backend-owned (DecisionTrace Engine / EV Engine).
 * trackedCount / coveragePercent are produced by the backend. The frontend
 * NEVER derives coveragePercent — it renders exactly what the backend returns.
 */
export interface DecisionTraceBlock {
  trackedCount: number | null;
  totalDecisions: number | null;
  coveragePercent: number | null;
  lastUpdated: string | null;
}

/**
 * TopReasoningItem — backend-owned final ordered reason (max 5). Polarity is
 * set by the backend (positive/warning). The frontend only renders the icon.
 */
export interface TopReasoningItem {
  text: string;
  polarity: 'positive' | 'warning';
}

export interface OpportunitySummary {
  totalOpportunities: number;
  tradable: number;
  watchlist: number;
  averageConfidence: number;
  averageEV: number;
  expectedValue: ExpectedValueBlock;
  decisionEngine: DecisionEngineBlock;
  marketBias: string;
  activeStrategies: string[];
  statistics?: {
    decisionTrace?: DecisionTraceBlock;
  };
  topReasoning?: TopReasoningItem[];
}

/**
 * OpportunityDecisionTrace — immutable, backend-owned audit record emitted once
 * by the EV Engine (Layer 19). Mirrors backend `DecisionTrace.to_dict()` shape
 * EXACTLY. The frontend displays it verbatim and never reconstructs it.
 */
export interface OpportunityDecisionTrace {
  probability: number | null;
  expectedValue?: number | null;
  riskScore?: number | null;
  capitalScore?: number | null;
  allocationRank?: number | null;
  rejectionReason?: string | null;
  selectedFeatures?: string[];
  modelVersion?: string;
  timestamp?: number;
}

export interface Opportunity {
  rank: number;
  id?: string | null;
  symbol: string;
  instrument?: string | null;
  direction?: string | null;
  strategy?: string | null;
  probability: number;
  confidence: number;
  expectedValue: number;
  brainScore: number;
  risk: string;
  liquidity: number;
  rewardRisk: number;
  action: string;
  expiry: string;
  currentPrice: number;
  entry: number;
  stopLoss: number;
  target1: number;
  target2: number;
  target3: number;
  badge?: string | null;
  lastEvaluated?: string | null;
  pinned: boolean;
  // ── Backend-owned real-time AI decision surface (passed through) ──
  // Consumed verbatim from /opportunities contract. Frontend is a read model.
  decisionState?: string | null;
  decisionScore?: number | null;
  evReasoning?: string | null;
  decisionTrace?: OpportunityDecisionTrace | null;
  rejectedFactors?: string[] | null;
  capital?: number | null;
  capitalPercent?: number | null;
  priority?: number | null;
  rewardRiskRatio?: number | null;
  quantity?: number | null;
  riskLevel?: string | null;
  availability?: string | null;
  updatedAt?: string | null;
}
