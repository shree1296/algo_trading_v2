import { dashboardApiClient } from "../shared/apiClient";
import type { PortfolioInsights, MarketCommentary } from "./types";

export async function getPortfolioInsights(): Promise<PortfolioInsights> {
  const resp = await dashboardApiClient.get<PortfolioInsights>("/api/v2/portfolio/insights");
  return resp.data;
}

export async function getMarketCommentary(): Promise<MarketCommentary> {
  const resp = await dashboardApiClient.get<MarketCommentary>("/api/v1/market/commentary");
  return resp.data;
}
