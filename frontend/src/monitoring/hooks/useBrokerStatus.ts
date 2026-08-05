import { usePolling } from "./usePolling";
import { getBrokerMonitoring } from "../services/monitoringApi";
import type { BrokerMonitoringResponse } from "../types/broker";

const DEFAULT: BrokerMonitoringResponse = {
  status: "", timestamp: "", broker: "Zerodha", connected: false, login: "not_authenticated",
  sessionValid: false, margin: 0, availableFunds: 0, ordersToday: 0, rejectedOrders: 0,
  apiLatencyMs: null, heartbeat: null,
};

export function useBrokerMonitoring() {
  return usePolling(getBrokerMonitoring, 1000, DEFAULT);
}
