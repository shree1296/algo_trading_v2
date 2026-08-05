import { useCallback } from "react";
import { usePortfolioPolling } from "./usePortfolioPolling";
import { getEquityCurve } from "../services/portfolioApi";
import type { EquityCurveResponse } from "../types/risk";

const DEFAULT: EquityCurveResponse = { points: [], updatedAt: "" };

export function useEquityCurve(timeframe = "1M") {
  const fetcher = useCallback(() => getEquityCurve(timeframe), [timeframe]);
  return usePortfolioPolling(fetcher, 5000, DEFAULT);
}

