export interface PortfolioSummaryResponse {
  portfolioValue: number | null;
  todayPnl: number | null;
  availableCapital: number | null;
  usedMargin: number | null;
  riskUtilization: number | null;
  winRate: number | null;
  profitFactor: number | null;
  openPositions: number;
  weeklyPnl: number | null;
  monthlyPnl: number | null;
  updatedAt: string;
}

export interface PortfolioSummaryData {
  totalCapital: number | null;
  availableCapital: number | null;
  usedMargin: number | null;
  exposure: number | null;
  leverage: number | null;
  cashBalance: number | null;
  realizedPnl: number | null;
  unrealizedPnl: number | null;
  netPortfolioValue: number | null;
  updatedAt: string;
}

