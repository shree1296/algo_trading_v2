export interface DrawdownResponse {
  currentDrawdown: number | null;
  maximumDrawdown: number | null;
  intradayDrawdown: number | null;
  weeklyDrawdown: number | null;
  recovery: number | null;
  drawdownDuration: number;
  riskLimit: number | null;
  currentUsage: number | null;
  remainingCapacity: number | null;
  updatedAt: string;
}

export interface PortfolioRiskResponse {
  portfolioHeat: number | null;
  netDelta: number;
  netGamma: number;
  netTheta: number;
  netVega: number;
  exposure: number | null;
  correlation: number | null;
  diversification: number | null;
  concentrationRisk: number | null;
  updatedAt: string;
}

export interface EquityCurveResponse {
  points: EquityPoint[];
  updatedAt: string;
}

export interface EquityPoint {
  time: string;
  equity: number;
  balance: number;
  drawdown: number;
  rollingReturn: number;
}

export interface PortfolioInsightsResponse {
  bias: string;
  summary: string;
  recommendation: string;
  confidence: number;
  factors: string[];
  updatedAt: string;
}

