import { usePortfolioPolling } from "./usePortfolioPolling";
import { getPortfolioSummary } from "../services/portfolioApi";
import type { PortfolioSummaryResponse } from "../types/portfolio";

const DEFAULT: PortfolioSummaryResponse = {
  portfolioValue: null, todayPnl: null, availableCapital: null,
  usedMargin: null, riskUtilization: null, winRate: null,
  profitFactor: null, openPositions: 0, weeklyPnl: null,
  monthlyPnl: null, updatedAt: "",
};

export function usePortfolioSummary() {
  return usePortfolioPolling(getPortfolioSummary, 1000, DEFAULT);
}

