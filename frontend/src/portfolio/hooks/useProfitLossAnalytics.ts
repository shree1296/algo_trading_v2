import { usePortfolioPolling } from "./usePortfolioPolling";
import { getProfitLossAnalytics } from "../services/portfolioApi";
import type { PnLAnalyticsResponse } from "../types/performance";

const DEFAULT: PnLAnalyticsResponse = {
  todayPnl: null, weeklyPnl: null, monthlyPnl: null, yearlyPnl: null,
  grossProfit: 0, grossLoss: 0, averageWin: 0, averageLoss: 0,
  largestWin: 0, largestLoss: 0, expectancy: 0, updatedAt: "",
};

export function useProfitLossAnalytics() {
  return usePortfolioPolling(getProfitLossAnalytics, 2000, DEFAULT);
}

