export interface PnLAnalyticsResponse {
  todayPnl: number | null;
  weeklyPnl: number | null;
  monthlyPnl: number | null;
  yearlyPnl: number | null;
  grossProfit: number;
  grossLoss: number;
  averageWin: number;
  averageLoss: number;
  largestWin: number;
  largestLoss: number;
  expectancy: number;
  updatedAt: string;
}

export interface PerformanceMetricsResponse {
  winRate: number;
  profitFactor: number;
  expectancy: number;
  averageWin: number;
  averageLoss: number;
  riskReward: number;
  recoveryFactor: number | null;
  sharpeRatio: number | null;
  sortinoRatio: number | null;
  calmarRatio: number | null;
  updatedAt: string;
}

