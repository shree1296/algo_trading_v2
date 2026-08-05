import { usePortfolioPolling } from "./usePortfolioPolling";
import { getDrawdown } from "../services/portfolioApi";
import type { DrawdownResponse } from "../types/risk";

const DEFAULT: DrawdownResponse = {
  currentDrawdown: null, maximumDrawdown: null, intradayDrawdown: null,
  weeklyDrawdown: null, recovery: null, drawdownDuration: 0,
  riskLimit: null, currentUsage: null, remainingCapacity: null, updatedAt: "",
};

export function useDrawdown() {
  return usePortfolioPolling(getDrawdown, 1000, DEFAULT);
}

