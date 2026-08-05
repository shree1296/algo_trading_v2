import { usePolling } from "./usePolling";
import { getWebSocketStatus } from "../services/monitoringApi";
import type { WebSocketStatusResponse } from "../types/websocket";

const DEFAULT: WebSocketStatusResponse = {
  status: "", timestamp: "", provider: "Zerodha", connection: "disconnected", connected: false,
  reconnectCount: 0, heartbeat: null, latencyMs: null, messagesPerSec: 0, droppedMessages: 0,
  lastTickTimestamp: null, lastHeartbeatTimestamp: null, subscriptionCount: 0, activeSubscriptionCount: 0,
};

export function useWebSocketStatus() {
  return usePolling(getWebSocketStatus, 1000, DEFAULT);
}
