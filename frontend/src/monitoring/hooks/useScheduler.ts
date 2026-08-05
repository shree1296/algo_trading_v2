import { usePolling } from "./usePolling";
import { getScheduler } from "../services/monitoringApi";
import type { SchedulerResponse } from "../types/scheduler";

const DEFAULT: SchedulerResponse = { status: "", timestamp: "", running: false, healthy: false, jobs: [] };

export function useScheduler() {
  return usePolling(getScheduler, 5000, DEFAULT);
}
