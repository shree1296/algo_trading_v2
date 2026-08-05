export interface BacktestRiskResponse {
  maxDrawdown: number;
  averageDrawdown: number;
  drawdownDuration: string;
  riskUtilization: number;
  exposure: number;
  volatility: number;
  consecutiveWins: number;
  consecutiveLosses: number;
  capitalAtRisk: number;
}

export interface BacktestInsightsResponse {
  strategy: string;
  summary: string;
  historicalPerformance: string;
  averageHolding: string;
  bestSession: string;
  recommendedDeployment: string;
  suggestedRisk: string;
  conditions: string[];
}

