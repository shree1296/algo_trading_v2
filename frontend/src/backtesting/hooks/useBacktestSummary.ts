import { useBacktestPolling } from "./useBacktestPolling";
import { getBacktestSummary } from "../services/backtestApi";
import type { BacktestSummaryResponse } from "../types/backtest";

const DEFAULT: BacktestSummaryResponse = {
  netProfit: 0, netLoss: 0, winRate: 0, profitFactor: 0, sharpe: 0, sortino: 0, cagr: 0,
  maxDrawdown: 0, recoveryFactor: 0, expectancy: 0, totalTrades: 0,
};

export function useBacktestSummary() {
  return useBacktestPolling(getBacktestSummary, 2000, DEFAULT);
}

