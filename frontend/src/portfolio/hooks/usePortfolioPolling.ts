import { usePolling } from "../../dashboard_v2/Hooks/usePolling";

export function usePortfolioPolling<T>(
  fetcher: () => Promise<T>,
  _intervalMs: number,
  defaultValue: T
): { data: T; loading: boolean; error: string | null } {
  const { data, isLoading, error } = usePolling<T>(fetcher, {
    initialLoading: true,
    errorMessage: "Failed to load portfolio data",
    cacheKey: fetcher.name || "portfolio-polling",
  });

  return {
    data: (data ?? defaultValue) as T,
    loading: isLoading,
    error,
  };
}

