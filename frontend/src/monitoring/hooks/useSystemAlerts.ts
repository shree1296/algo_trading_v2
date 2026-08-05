import { usePolling } from "./usePolling";
import { getSystemAlerts } from "../services/monitoringApi";
import type { AlertsResponse } from "../types/alerts";

const DEFAULT: AlertsResponse = { status: "", timestamp: "", alerts: [], critical: 0, warnings: 0, total: 0 };

export function useSystemAlerts() {
  return usePolling(getSystemAlerts, 1000, DEFAULT);
}
