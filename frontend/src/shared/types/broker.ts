export interface DashboardBrokerConnectionStatus {
  broker: {
    connected: boolean;
    status: string;
    provider: string;
  };
  session: {
    valid: boolean;
    expires_at?: string;
    remaining_seconds?: number;
  };
  funds: {
    available: number | null;
    used: number | null;
    total: number | null;
  };
  positions: {
    open_count: number;
    items: Array<{
      symbol: string;
      quantity: number;
      entry_price: number;
      average_price: number;
      pnl: number;
      product: string;
    }>;
  };
  orders: {
    today_count: number;
    pending_count: number;
    rejected_count: number;
    total_count?: number;
    sell_count?: number;
    execution_health?: number | null;
    items: {
      today: Array<{
        order_id: string;
        symbol: string;
        status: string;
        quantity: number;
      }>;
      pending: Array<{
        order_id: string;
        symbol: string;
        status: string;
        quantity: number;
      }>;
      rejected: Array<{
        order_id: string;
        symbol: string;
        status: string;
        rejection_reason: string;
      }>;
    };
  };
  performance: {
    average_fill_time_ms: number | null;
    last_api_latency_ms: number | null;
    last_api_time: string | null;
  };
  errors: {
    last_error: string | null;
    last_error_time: string | null;
  };
  protection?: {
    circuit_breaker: Record<string, unknown>;
    rate_limiter: Record<string, unknown>;
  };
  timestamp: string;
}

