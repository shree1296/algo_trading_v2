import { usePortfolioPolling } from "./usePortfolioPolling";
import { getPortfolioInsights } from "../services/portfolioApi";
import type { PortfolioInsightsResponse } from "../types/risk";

const DEFAULT: PortfolioInsightsResponse = {
  bias: "", summary: "", recommendation: "", confidence: 0,
  factors: [], updatedAt: "",
};

export function usePortfolioInsights() {
  return usePortfolioPolling(getPortfolioInsights, 5000, DEFAULT);
}

