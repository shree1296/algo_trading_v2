import { usePortfolioPolling } from "./usePortfolioPolling";
import { getClosedTrades } from "../services/portfolioApi";
import type { ClosedTradesResponse } from "../types/trade";

const DEFAULT: ClosedTradesResponse = { trades: [], count: 0, updatedAt: "" };

export function useClosedTrades() {
  return usePortfolioPolling(getClosedTrades, 2000, DEFAULT);
}

