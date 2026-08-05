import { usePolling } from "../../dashboard_v2/Hooks/usePolling";
import { getMarketLeaders } from "../services/marketApi";

export function useMarketLeaders() {
  const { data, isLoading, error, refresh } = usePolling(getMarketLeaders, {
    initialLoading: true,
    errorMessage: "Market leaders unavailable",    cacheKey: "market-intelligence:leaders",  });

  return {
    leaders: data,
    loading: isLoading,
    error,
    refresh,
  };
}
