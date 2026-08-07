import { dashboardApiClient } from "../shared/apiClient";
import type { PortfolioCapital, DashboardHeaderInfo } from "./types";

export async function getPortfolioCapital(): Promise<PortfolioCapital> {
  const resp = await dashboardApiClient.get<PortfolioCapital>("/api/v2/portfolio/capital");
  return resp.data;
}

export async function getDashboardHeader(): Promise<DashboardHeaderInfo> {
  const resp = await dashboardApiClient.get<DashboardHeaderInfo>("/api/v1/dashboard/header");
  return resp.data;
}
