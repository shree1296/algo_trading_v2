/**
 * AIInsights widget types — maps to GET /api/v2/portfolio/insights
 * (map_insights) and GET /api/v1/market/commentary (map_commentary_response).
 */

export interface PortfolioInsights {
  bias: string;
  summary: string;
  recommendation: string;
  confidence: number;
  factors: unknown[];
  updatedAt: string | null;
}

export interface MarketCommentary {
  [key: string]: unknown;
}
