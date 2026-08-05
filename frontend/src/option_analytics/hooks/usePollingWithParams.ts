import { useState, useEffect, useRef, useCallback } from "react";
import { useOptionAnalyticsContext } from "./useOptionAnalyticsContext";

/**
 * Generic polling hook that re-fetches when instrument/expiry changes.
 * Uses the shared dashboard refresh manager or its own internal interval.
 */
export function usePollingWithParams<T>(
  fetcher: (instrument: string, expiry: string) => Promise<T>,
  intervalMs: number,
  defaultValue: T
): { data: T; loading: boolean; error: string | null } {
  const { instrument, expiry } = useOptionAnalyticsContext();
  const [data, setData] = useState<T>(defaultValue);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const intervalRef = useRef<ReturnType<typeof setInterval> | undefined>(undefined);
  const mountedRef = useRef(true);

  const fetchData = useCallback(async () => {
    try {
      const result = await fetcher(instrument, expiry);
      if (mountedRef.current) {
        setData(result);
        setError(null);
      }
    } catch (e: unknown) {
      if (mountedRef.current) {
        setError(e instanceof Error ? e.message : String(e));
      }
    } finally {
      if (mountedRef.current) setLoading(false);
    }
  }, [fetcher, instrument, expiry]);

  useEffect(() => {
    mountedRef.current = true;
    setLoading(true);
    fetchData();

    intervalRef.current = setInterval(fetchData, intervalMs);

    return () => {
      mountedRef.current = false;
      if (intervalRef.current) clearInterval(intervalRef.current);
    };
  }, [fetchData, intervalMs]);

  return { data, loading, error };
}
