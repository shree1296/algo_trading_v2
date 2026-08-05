export interface BacktestRunRequest {
  strategyId: string;
  instrument: string;
  dateFrom: string;
  dateTo: string;
  timeframe: string;
  initialCapital: number;
  positionSize: number;
  commission: number;
  slippage: number;
  riskPercent: number;
  maxPositions: number;
}

export interface BacktestRunResponse {
  runId: string;
  status: string;
}

export interface BacktestConfigurationResponse {
  instruments: string[];
  timeframes: string[];
  defaultCapital: number;
  defaultCommission: number;
  defaultSlippage: number;
  defaultRiskPercent: number;
  maxPositions: number;
}

export interface ExecutionStatusResponse {
  runId: string;
  status: string;
  progress: number;
  elapsedTime: string;
  remainingTime: string;
  tradesProcessed: number;
  currentDate: string;
  errors: string[];
  warnings: string[];
}

export interface BacktestSummaryResponse {
  netProfit: number;
  netLoss: number;
  winRate: number;
  profitFactor: number;
  sharpe: number;
  sortino: number;
  cagr: number;
  maxDrawdown: number;
  recoveryFactor: number;
  expectancy: number;
  totalTrades: number;
}

export interface BacktestHistoryResponse {
  runs: {
    runId: string;
    strategy: string;
    instrument: string;
    startedAt: string;
    completedAt: string;
    status: string;
    progress: number;
  }[];
}

export interface BacktestRunDetails {
  runId: string;
  strategyId: string;
  instrument: string;
  dateFrom: string;
  dateTo: string;
  timeframe: string;
  initialCapital: number;
  status: string;
  progress: number;
  startedAt: string;
  completedAt: string | null;
  tradesCount: number;
}

