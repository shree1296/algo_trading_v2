import { dashboardApiClient } from "../shared/apiClient";
import type { ScannerStatus, ScannerRuntime, ScannerCandidates } from "./types";

export async function getScannerStatus(): Promise<ScannerStatus> {
  const resp = await dashboardApiClient.get<ScannerStatus>("/api/v1/scanner/status");
  return resp.data;
}

export async function getScannerRuntime(): Promise<ScannerRuntime> {
  const resp = await dashboardApiClient.get<ScannerRuntime>("/api/v1/scanner/runtime");
  return resp.data;
}

export async function getScannerCandidates(): Promise<ScannerCandidates> {
  const resp = await dashboardApiClient.get<ScannerCandidates>("/api/v1/scanner/candidates");
  return resp.data;
}
