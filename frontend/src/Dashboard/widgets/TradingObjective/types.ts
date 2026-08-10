/**
 * TradingObjective widget types — maps to GET /api/v1/market/regime
 * (map_regime_response) and GET /api/v1/current-decision.
 */

export interface MarketRegime {
  regime?: string | null;
  regimeName?: string | null;
  volatility?: string | null;
  riskAppetite?: string | null;
  trend?: string | null;
  [key: string]: unknown;
}

export interface CurrentDecision {
  status: string;
  state: string;
  symbol: string;
  instrument?: Record<string, unknown> | null;
  action: string | null;
  probability: number | null;
  confidence: number | null;
  risk: string;
  adaptive: string;
  executionStatus: string;
  executionBadge: string;
  institutionalReasons: unknown[];
  marketStatus: string;
  brainScore: number | null;
  scannerScore: number | null;
  liquidity: string;
  latencyMs: number | null;
  eventName: string | null;
  pipeline: PipelineStage[];
  laston?: string | null;
  nextScan?: string | null;
  signalTimestamp: string | null;
  signalId: string | null;
  rejectedBy: string | null;
  rejectionReason: string | null;
  rejectionRule: string | null;
  traceId: string | null;
  lastUpdated: string | null;
  decisionAgeMs: number | null;
  stateAgeMs: number | null;
}

export interface PipelineMetric {
  value: string;
}

/**
 * AI Decision Pipeline stage — contract mirrors the backend
 * CurrentDecisionService._build_pipeline() exactly.
 *
 * Backend is the single source of truth. The frontend renders values as
 * received and shows "N/A" whenever primary/secondary are null.
 */
export interface PipelineStage {
  id: string;
  label: string;
  title?: string;
  /** lifecycle only: COMPLETED | RUNNING | REJECTED | N/A */
  state?: string | null;
  /** the ONE metric owned by this layer (null when unavailable) */
  primary?: PipelineMetric | null;
  /** supporting metric from the same layer (null when unavailable) */
  secondary?: PipelineMetric | null;
  /** owning layer, e.g. "Layer6" — for traceability/debug drawers */
  source?: string | null;
  status?: string | null;
  lastUpdated?: string | null;
}
