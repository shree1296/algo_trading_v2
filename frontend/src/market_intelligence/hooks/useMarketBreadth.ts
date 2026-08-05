import { usePolling } from "../../dashboard_v2/Hooks/usePolling";
import { getMarketBreadth } from "../services/marketApi";

export function useMarketBreadth() {
  const { data, isLoading, error, refresh } = usePolling(getMarketBreadth, {
    initialLoading: true,
    errorMessage: "Market breadth unavailable",
    cacheKey: "market-intelligence:breadth",
  });

  return {
    breadth: data,
    loading: isLoading,
    error,
    refresh,
  };
}
