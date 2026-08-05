export interface OpenPosition {
  symbol: string;
  instrument: string;
  direction: string;
  quantity: number;
  averageEntry: number;
  currentPrice: number;
  unrealizedPnl: number;
  todayPnl: number;
  target: number | null;
  stop: number | null;
  holdingTime: number;
  risk: number;
  status: string;
  entryTime: string;
}

export interface OpenPositionsResponse {
  positions: OpenPosition[];
  count: number;
  updatedAt: string;
}

