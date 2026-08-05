import { usePolling } from "./usePolling";
import { getLogs } from "../services/monitoringApi";
import type { LogsResponse } from "../types/logs";

const DEFAULT: LogsResponse = { status: "", timestamp: "", logs: [], total: 0, limit: 100 };

export function useLogs() {
  return usePolling(getLogs, 1000, DEFAULT);
}
