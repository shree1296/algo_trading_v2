import { useCallback } from "react";
import { getBacktestStrategies } from "../services/backtestApi";
import { usePolling as useSharedPolling } from "../../dashboard_v2/Hooks/usePolling";
import type { BacktestStrategiesResponse } from "../types/strategy";

const DEFAULT: BacktestStrategiesResponse = { strategies: [] };

export function useBacktestStrategies() {
  const fetchStrategies = useCallback(async (): Promise<BacktestStrategiesResponse> => {
    return getBacktestStrategies();
  }, []);

  const { data, isLoading, error } = useSharedPolling<BacktestStrategiesResponse>(fetchStrategies, {
    initialLoading: true,
    cacheKey: "backtest-strategies",
    errorMessage: "Failed to load backtest strategies",
  });

  return { data: data ?? DEFAULT, loading: isLoading, error };
}

