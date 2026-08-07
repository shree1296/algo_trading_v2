import { useWidgetData } from "../shared/useWidgetData";
import { getMonitoringRuntime, getPlatformHealth } from "./monitoringApi";
import type { MonitoringRuntime, PlatformHealth } from "./types";

export function useMonitoringRuntime() {
  return useWidgetData<MonitoringRuntime>(
    getMonitoringRuntime,
    "Failed to load monitoring runtime",
  );
}

export function usePlatformHealth() {
  return useWidgetData<PlatformHealth>(
    getPlatformHealth,
    "Failed to load platform health",
  );
}
