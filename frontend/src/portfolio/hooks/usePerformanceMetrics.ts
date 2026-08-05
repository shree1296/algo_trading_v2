import { usePortfolioPolling } from "./usePortfolioPolling";
import { getPerformanceMetrics } from "../services/portfolioApi";
import type { PerformanceMetricsResponse } from "../types/performance";

const DEFAULT: PerformanceMetricsResponse = {
  winRate: 0, profitFactor: 0, expectancy: 0, averageWin: 0, averageLoss: 0,
  riskReward: 0, recoveryFactor: null, sharpeRatio: null,
  sortinoRatio: null, calmarRatio: null, updatedAt: "",
};

export function usePerformanceMetrics() {
  return usePortfolioPolling(getPerformanceMetrics, 2000, DEFAULT);
}

