export interface ClosedTrade {
  exitTime: string;
  entryTime: string;
  symbol: string;
  strategy: string;
  direction: string;
  quantity: number;
  entry: number;
  exit: number;
  profitLoss: number;
  holdingTime: number;
  result: string;
  reason: string;
  executionId: string;
}

export interface ClosedTradesResponse {
  trades: ClosedTrade[];
  count: number;
  updatedAt: string;
}

