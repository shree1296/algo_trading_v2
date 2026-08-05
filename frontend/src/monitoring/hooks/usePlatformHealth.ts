import { usePolling } from "./usePolling";
import { getPlatformHealth } from "../services/monitoringApi";
import type { PlatformHealthResponse } from "../services/monitoringApi";

const DEFAULT: PlatformHealthResponse = {
  status: "", timestamp: "",
  overall: { status: "unknown", color: "unknown", score: 0 },
  runtime: { status: "unknown", color: "unknown" },
  broker: { status: "unknown", color: "unknown" },
  feed: { status: "unknown", color: "unknown" },
  scheduler: { status: "unknown", color: "unknown" },
  eventBus: { status: "unknown", color: "unknown" },
  cpu: { value: "0%", status: "unknown", color: "unknown" },
  memory: { value: "0%", status: "unknown", color: "unknown" },
  uptime: { value: "0h", status: "unknown", color: "unknown" },
  errorCount: 0,
};

export function usePlatformHealth() {
  return usePolling(getPlatformHealth, 1000, DEFAULT);
}
