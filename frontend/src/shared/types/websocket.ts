export interface WebSocketStatusResponse {
  status: string;
  timestamp: string;
  provider: string;
  connection: string;
  connected: boolean;
  reconnectCount: number;
  heartbeat: string | null;
  latencyMs: number | null;
  messagesPerSec: number;
  droppedMessages: number;
  lastTickTimestamp: string | null;
  lastHeartbeatTimestamp: string | null;
  subscriptionCount: number;
  activeSubscriptionCount: number;
}

