import { useBacktestPolling } from "./useBacktestPolling";
import { getBacktestInsights } from "../services/backtestApi";
import type { BacktestInsightsResponse } from "../types/risk";

const DEFAULT: BacktestInsightsResponse = {
  strategy: "", summary: "", historicalPerformance: "", averageHolding: "", bestSession: "",
  recommendedDeployment: "", suggestedRisk: "", conditions: [],
};

export function useBacktestInsights() {
  return useBacktestPolling(getBacktestInsights, 5000, DEFAULT);
}

