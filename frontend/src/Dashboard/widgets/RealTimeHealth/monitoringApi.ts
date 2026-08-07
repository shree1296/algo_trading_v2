import { dashboardApiClient } from "../shared/apiClient";
import type { MonitoringRuntime, PlatformHealth } from "./types";

export async function getMonitoringRuntime(): Promise<MonitoringRuntime> {
  const resp = await dashboardApiClient.get<MonitoringRuntime>("/api/v1/monitoring/runtime");
  return resp.data;
}

export async function getPlatformHealth(): Promise<PlatformHealth> {
  const resp = await dashboardApiClient.get<PlatformHealth>("/api/v1/monitoring/health");
  return resp.data;
}
