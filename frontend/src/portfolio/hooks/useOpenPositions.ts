import { usePortfolioPolling } from "./usePortfolioPolling";
import { getOpenPositions } from "../services/portfolioApi";
import type { OpenPositionsResponse } from "../types/position";

const DEFAULT: OpenPositionsResponse = { positions: [], count: 0, updatedAt: "" };

export function useOpenPositions() {
  return usePortfolioPolling(getOpenPositions, 500, DEFAULT);
}

