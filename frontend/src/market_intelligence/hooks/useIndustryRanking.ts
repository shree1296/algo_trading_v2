import { usePolling } from "../../shared/hooks/usePolling";
import { getIndustryRanking } from "../services/marketApi";

export function useIndustryRanking() {
  const { data, isLoading, error, refresh } = usePolling(getIndustryRanking, {
    initialLoading: true,
    errorMessage: "Industry ranking unavailable",
    cacheKey: "market-intelligence:industry-ranking",
  });

  return {
    industries: data ?? [],
    loading: isLoading,
    error,
    refresh,
  };
}
