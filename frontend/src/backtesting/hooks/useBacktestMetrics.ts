import { useBacktestPolling } from "./useBacktestPolling";
import { getBacktestMetrics } from "../services/backtestApi";
import type { BacktestMetricsResponse } from "../types/metrics";

const DEFAULT: BacktestMetricsResponse = {
  netProfit: 0, grossProfit: 0, grossLoss: 0, winRate: 0, averageWin: 0, averageLoss: 0,
  largestWin: 0, largestLoss: 0, profitFactor: 0, expectancy: 0, recoveryFactor: 0,
  sharpeRatio: 0, sortinoRatio: 0, calmarRatio: 0, ulcerIndex: 0, averageHoldingTime: "",
};

export function useBacktestMetrics() {
  return useBacktestPolling(getBacktestMetrics, 3000, DEFAULT);
}

