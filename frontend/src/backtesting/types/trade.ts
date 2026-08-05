export interface Trade {
  tradeNo: number;
  date: string;
  instrument: string;
  direction: string;
  entry: number;
  exit: number;
  quantity: number;
  pnl: number;
  duration: string;
  strategy: string;
  signal: string;
  exitReason: string;
}

export interface BacktestTradesResponse {
  runId: string;
  total: number;
  trades: Trade[];
}

