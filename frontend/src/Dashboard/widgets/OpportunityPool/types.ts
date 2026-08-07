/**
 * Opportunity widget types — maps to GET /api/v1/opportunities/summary
 * (map_summary) and GET /api/v1/opportunities (map_opportunity_list).
 */

export interface OpportunitySummary {
  totalOpportunities: number;
  tradable: number;
  watchlist: number;
  averageConfidence: number;
  averageEV: number;
  marketBias: string;
  activeStrategies: string[];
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
}
