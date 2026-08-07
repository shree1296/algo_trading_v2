import { useState, useEffect, useRef } from "react";

export function useLearningPolling<T>(
  fetcher: () => Promise<T>,
  intervalMs: number,
  defaultValue: T
): { data: T; loading: boolean; error: string | null } {
  const [data, setData] = useState<T>(defaultValue);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const mountedRef = useRef(true);
  const hasData = useRef(false);
  // Keep the latest fetcher in a ref so its identity never triggers effect re-runs.
  const fetcherRef = useRef(fetcher);
  fetcherRef.current = fetcher;

  useEffect(() => {
    mountedRef.current = true;
    // Show loading only on the very first mount, before any data arrives.
    if (!hasData.current) setLoading(true);

    const doFetch = async () => {
      try {
        const result = await fetcherRef.current();
        if (mountedRef.current) {
          setData(result);
          setError(null);
          hasData.current = true;
        }
      } catch (e: unknown) {
        if (mountedRef.current) {
          setError(e instanceof Error ? e.message : String(e));
        }
      } finally {
        if (mountedRef.current) setLoading(false);
      }
    };

    doFetch();
    const interval = setInterval(doFetch, intervalMs);

    return () => {
      mountedRef.current = false;
      clearInterval(interval);
    };
  }, [intervalMs]);

  return { data, loading, error };
}
