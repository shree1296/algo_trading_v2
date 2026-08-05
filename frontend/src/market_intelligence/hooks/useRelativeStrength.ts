import { usePolling } from "../../dashboard_v2/Hooks/usePolling";
import { getRelativeStrength } from "../services/marketApi";

export function useRelativeStrength() {
  const { data, isLoading, error, refresh } = usePolling(getRelativeStrength, {
    initialLoading: true,
    errorMessage: "Relative strength unavailable",
    cacheKey: "market-intelligence:relative-strength",
  });

  return {
    items: data ?? [],
    loading: isLoading,
    error,
    refresh,
  };
}
