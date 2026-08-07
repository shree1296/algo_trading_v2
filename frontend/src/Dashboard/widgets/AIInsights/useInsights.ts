import { useWidgetData } from "../shared/useWidgetData";
import { getPortfolioInsights, getMarketCommentary } from "./insightsApi";
import type { PortfolioInsights, MarketCommentary } from "./types";

export function usePortfolioInsights() {
  return useWidgetData<PortfolioInsights>(
    getPortfolioInsights,
    "Failed to load portfolio insights",
  );
}

export function useMarketCommentary() {
  return useWidgetData<MarketCommentary>(
    getMarketCommentary,
    "Failed to load market commentary",
  );
}
