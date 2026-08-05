import { usePolling } from "../../dashboard_v2/Hooks/usePolling";
import { getMarketSummary } from "../services/marketApi";

export function useMarketSummary() {
  const { data, isLoading, error, refresh } = usePolling(getMarketSummary, {
    initialLoading: true,
    errorMessage: "Market summary unavailable",
    cacheKey: "market-intelligence:summary",
  });

  return {
    summary: data,
    loading: isLoading,
    error,
    refresh,
  };
}
