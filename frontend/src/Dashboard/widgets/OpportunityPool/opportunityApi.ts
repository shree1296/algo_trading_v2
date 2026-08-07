import { dashboardApiClient } from "../shared/apiClient";
import type { OpportunitySummary, Opportunity } from "./types";

export async function getOpportunitySummary(): Promise<OpportunitySummary> {
  const resp = await dashboardApiClient.get<OpportunitySummary>("/api/v1/opportunities/summary");
  return resp.data;
}

export async function getOpportunities(): Promise<Opportunity[]> {
  const resp = await dashboardApiClient.get<Opportunity[]>("/api/v1/opportunities");
  return resp.data;
}
