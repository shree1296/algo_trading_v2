import { useCallback } from "react";
import { useBacktestContext } from "../providers/BacktestProvider";
import { usePolling as useSharedPolling } from "../../dashboard_v2/Hooks/usePolling";

export function useBacktestPolling<T>(
  fetcher: (runId: string) => Promise<T>,
  _intervalMs: number,
  defaultValue: T,
  enabled: boolean = true,
): { data: T; loading: boolean; error: string | null } {
  const { runId } = useBacktestContext();

  const fetchData = useCallback(async () => {
    if (!runId || !enabled) {
      return defaultValue;
    }
    return fetcher(runId);
  }, [defaultValue, enabled, fetcher, runId]);

  const cacheKey = `backtest:${runId ?? "no-run"}:${fetcher.name || "poll"}`;
  const { data, isLoading, error } = useSharedPolling<T>(fetchData, {
    enabled: !!enabled && !!runId,
    initialLoading: true,
    cacheKey,
    errorMessage: "Failed to load backtest data",
  });

  return {
    data: (data ?? defaultValue) as T,
    loading: isLoading,
    error,
  };
}

