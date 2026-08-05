export interface BacktestMetricsResponse {
  netProfit: number;
  grossProfit: number;
  grossLoss: number;
  winRate: number;
  averageWin: number;
  averageLoss: number;
  largestWin: number;
  largestLoss: number;
  profitFactor: number;
  expectancy: number;
  recoveryFactor: number;
  sharpeRatio: number;
  sortinoRatio: number;
  calmarRatio: number;
  ulcerIndex: number;
  averageHoldingTime: string;
}

export interface EquityCurvePoint {
  date: string;
  balance: number;
  equity: number;
  drawdown: number;
  benchmark: number;
  rollingReturn: number;
}

export interface EquityCurveResponse {
  runId: string;
  points: EquityCurvePoint[];
}

