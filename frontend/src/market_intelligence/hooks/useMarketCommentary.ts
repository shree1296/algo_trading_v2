import { usePolling } from "../../shared/hooks/usePolling";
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
