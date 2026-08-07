import { dashboardApiClient } from "../shared/apiClient";
import type { MarketRegime, CurrentDecision } from "./types";

export async function getMarketRegime(): Promise<MarketRegime> {
  const resp = await dashboardApiClient.get<MarketRegime>("/api/v1/market/regime");
  return resp.data;
}

export async function getCurrentDecision(): Promise<CurrentDecision> {
  const resp = await dashboardApiClient.get<CurrentDecision>("/api/v1/current-decision");
  return resp.data;
}
