import { useBacktestPolling } from "./useBacktestPolling";
import { getBacktestTrades } from "../services/backtestApi";
import type { BacktestTradesResponse } from "../types/trade";

const DEFAULT: BacktestTradesResponse = { runId: "", total: 0, trades: [] };

export function useBacktestTrades() {
  return useBacktestPolling(getBacktestTrades, 3000, DEFAULT);
}

