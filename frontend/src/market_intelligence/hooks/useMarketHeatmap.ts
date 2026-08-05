import { usePolling } from "../../dashboard_v2/Hooks/usePolling";
import { getMarketHeatmap } from "../services/marketApi";

export function useMarketHeatmap() {
  const { data, isLoading, error, refresh } = usePolling(getMarketHeatmap, {
    initialLoading: true,
    errorMessage: "Market heatmap unavailable",
    cacheKey: "market-intelligence:heatmap",
  });

  return {
    items: data ?? [],
    loading: isLoading,
    error,
    refresh,
  };
}
