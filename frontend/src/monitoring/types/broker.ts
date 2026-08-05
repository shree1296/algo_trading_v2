export interface BrokerMonitoringResponse {
  status: string;
  timestamp: string;
  broker: string;
  connected: boolean;
  login: string;
  sessionValid: boolean;
  margin: number;
  availableFunds: number;
  ordersToday: number;
  rejectedOrders: number;
  apiLatencyMs: number | null;
  heartbeat: string | null;
}
