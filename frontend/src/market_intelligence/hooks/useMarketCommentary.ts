import { usePolling } from "../../dashboard_v2/Hooks/usePolling";
import { getMarketCommentary } from "../services/marketApi";

export function useMarketCommentary() {
  const { data, isLoading, error, refresh } = usePolling(getMarketCommentary, {
    initialLoading: true,
    errorMessage: "Market commentary unavailable",
    cacheKey: "market-intelligence:commentary",
  });

  return {
    commentary: data,
    loading: isLoading,
    error,
    refresh,
  };
}
