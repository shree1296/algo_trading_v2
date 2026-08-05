import { usePolling } from "./usePolling";
import { getSystemMetrics } from "../services/monitoringApi";
import type { SystemMetricsResponse } from "../types/metrics";

const DEFAULT: SystemMetricsResponse = {
  status: "", timestamp: "",
  cpu: { percent: 0, perCore: [], status: "unknown" },
  memory: { percent: 0, totalGb: 0, usedGb: 0, availableGb: 0, status: "unknown" },
  disk: { percent: 0, totalGb: 0, usedGb: 0, freeGb: 0, status: "unknown" },
  network: { bytesSentMb: 0, bytesReceivedMb: 0, packetsSent: 0, packetsReceived: 0 },
  process: { threads: 0, openFiles: 0, quoteCount: 0 },
  database: { status: "unknown", connections: 0, responseTimeMs: null },
  cache: { status: "unknown", size: 0, hitRate: null },
  queue: { depth: 0, status: "unknown" },
};

export function useSystemMetrics() {
  return usePolling(getSystemMetrics, 2000, DEFAULT);
}
