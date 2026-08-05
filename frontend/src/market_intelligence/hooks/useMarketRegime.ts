import { usePolling } from "../../dashboard_v2/Hooks/usePolling";
import { getMarketRegime } from "../services/marketApi";

export function useMarketRegime() {
  const { data, isLoading, error, refresh } = usePolling(getMarketRegime, {
    initialLoading: true,
    errorMessage: "Market regime unavailable",
    cacheKey: "market-intelligence:regime",
  });

  return {
    regime: data,
    loading: isLoading,
    error,
    refresh,
  };
}
