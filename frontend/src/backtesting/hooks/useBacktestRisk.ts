import { useBacktestPolling } from "./useBacktestPolling";
import { getBacktestRisk } from "../services/backtestApi";
import type { BacktestRiskResponse } from "../types/risk";

const DEFAULT: BacktestRiskResponse = {
  maxDrawdown: 0, averageDrawdown: 0, drawdownDuration: "", riskUtilization: 0, exposure: 0,
  volatility: 0, consecutiveWins: 0, consecutiveLosses: 0, capitalAtRisk: 0,
};

export function useBacktestRisk() {
  return useBacktestPolling(getBacktestRisk, 3000, DEFAULT);
}

