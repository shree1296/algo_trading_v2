import { usePolling } from "./usePolling";
import { getRuntimeHealth } from "../services/monitoringApi";
import type { RuntimeHealthResponse } from "../types/runtime";

const DEFAULT: RuntimeHealthResponse = {
  status: "", timestamp: "",
  application: { status: "unknown", runningSince: null, version: "", mode: "", serviceCount: 0, runningServiceCount: 0, initializedServiceCount: 0 },
  resources: { memoryUsageMb: 0, cpuPercent: 0, threads: 0, openConnections: 0, gcCollections: 0 },
  services: {},
};

export function useRuntimeHealth() {
  return usePolling(getRuntimeHealth, 1000, DEFAULT);
}
