import { useCallback } from "react";
import { usePolling as useSharedPolling } from "../../dashboard_v2/Hooks/usePolling";

export function usePolling<T>(
  fetcher: () => Promise<T>,
  intervalMs: number,
  defaultValue: T,
  enabled: boolean = true
): { data: T; loading: boolean; error: string | null } {
  const cacheKey = fetcher.name || "monitoring-polling";
  const { data, isLoading, error } = useSharedPolling<T>(fetcher, {
    enabled,
    initialLoading: true,
    cacheKey,
    errorMessage: "Failed to load monitoring data",
  });

  return {
    data: (data ?? defaultValue) as T,
    loading: isLoading,
    error,
  };
}
