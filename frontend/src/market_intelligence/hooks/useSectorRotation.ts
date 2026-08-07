import { usePolling } from "../../shared/hooks/usePolling";
import { getSectorRotation } from "../services/marketApi";

export function useSectorRotation() {
  const { data, isLoading, error, refresh } = usePolling(getSectorRotation, {
    initialLoading: true,
    errorMessage: "Sector rotation unavailable",
    cacheKey: "market-intelligence:sector-rotation",
  });

  return {
    sectors: data ?? [],
    loading: isLoading,
    error,
    refresh,
  };
}
