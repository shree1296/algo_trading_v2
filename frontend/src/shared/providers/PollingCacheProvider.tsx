/**
 * ================================================================
 * PollingCacheProvider — Single Request per Endpoint
 * Layer 0 — Shared Infrastructure
 * ================================================================
 *
 * Architecture:
 *
 *   PollingCacheProvider            (one timer per endpoint)
 *   ├── endpoint key → {           (shared cached state)
 *   │     data,                    (last successful response)
 *   │     loading,
 *   │     error,
 *   │     subscribers: Set<id>,    (track consumers)
 *   │     timer,
 *   │     inFlight: Promise|null   (request deduplication)
 *   │     fetcher                  (original fetcher for invalidate)
 *   │   }
 *   ├── subscribe(key, fetcher, intervalMs, subscriberId)
 *   ├── unsubscribe(key, subscriberId)
 *   └── invalidate(key)
 *
 * Rules:
 *   - ONE network request per endpoint at a time.
 *   - No timer is active while an endpoint has zero subscribers.
 *   - Concurrent subscribers share the same cached response.
 *   - On unmount, subscribers deregister and timer stops when the
 *     last subscriber leaves (automatic cleanup).
 *
 * This provider MUST wrap all pages that use usePollingCache.
 * It is composed by DashboardProvider.
 * ================================================================
 */

import React, {
  createContext,
  useCallback,
  useContext,
  useMemo,
  useRef,
  useState,
  type ReactNode,
} from "react";

/** Fetcher function type. */
type Fetcher<T> = () => Promise<T>;

/** Minimal subscription record per endpoint. */
interface EndpointRecord<T = unknown> {
  data: T | null;
  loading: boolean;
  error: string | null;
  lastUpdatedAt: number | null;
  subscribers: Set<string>;
  timer: ReturnType<typeof setInterval> | null;
  inFlight: Promise<T> | null;
  fetchCount: number;
  fetcher: Fetcher<T> | null;
}

/** Cache is module-level so it survives provider remounts within an app session. */
const cacheRef: Record<string, EndpointRecord<unknown>> = {};

interface PollingCacheContextValue {
  /** Subscribe a consumer to an endpoint. Returns cached state. */
  subscribe: <T>(
    key: string,
    fetcher: Fetcher<T>,
    intervalMs: number,
    subscriberId: string,
  ) => void;
  /** Unsubscribe a consumer. Stops the shared timer when last leaves. */
  unsubscribe: (key: string, subscriberId: string) => void;
  /** Force-invalidate an endpoint (refetch immediately). */
  invalidate: (key: string) => void;
  /** Snapshot the current cache for observability / audits. */
  snapshot: () => Record<string, unknown>;
}

const PollingCacheContext = createContext<PollingCacheContextValue | null>(null);

let nextSubscriberId = 0;

function nextId(): string {
  nextSubscriberId += 1;
  return `sub-${nextSubscriberId}-${Date.now()}`;
}

/** Create a fresh empty record for an endpoint. */
function createRecord<T>(fetcher: Fetcher<T> | null): EndpointRecord<T> {
  return {
    data: null,
    loading: false,
    error: null,
    lastUpdatedAt: null,
    subscribers: new Set<string>(),
    timer: null,
    inFlight: null,
    fetchCount: 0,
    fetcher,
  };
}

export function PollingCacheProvider({ children }: { children: ReactNode }) {
  // Version bump forces consumers to re-render when data changes.
  const [, setVersion] = useState(0);
  const bumpVersion = useCallback(() => setVersion((v) => v + 1), []);
  // Keep a ref to the cache so callbacks capture stable object identity.
  const cache = useRef<Record<string, EndpointRecord<unknown>>>(cacheRef);
  // Bump version on mount so initial data flows to consumers
  React.useEffect(() => { bumpVersion(); }, []); // eslint-disable-line react-hooks/exhaustive-deps

  const fetchEndpoint = useCallback(
    async <T,>(key: string, fetcher: Fetcher<T>) => {
      const record = (cache.current[key] ??= createRecord<T>(fetcher));

      // Request deduplication: if a fetch is already in flight, return its promise.
      if (record.inFlight) {
        return record.inFlight as Promise<T>;
      }

      record.loading = true;
      bumpVersion();

      const promise = (async () => {
        try {
          const result = await fetcher();
          record.data = result;
          record.error = null;
          record.lastUpdatedAt = Date.now();
          record.fetchCount += 1;
          return result;
        } catch (e: unknown) {
          record.error = e instanceof Error ? e.message : String(e);
          throw e;
        } finally {
          record.loading = false;
          bumpVersion();
        }
      })();

      record.inFlight = promise;
      try {
        return await promise;
      } finally {
        record.inFlight = null;
      }
    },
    [bumpVersion],
  );

  const subscribe = useCallback(
    <T,>(key: string, fetcher: Fetcher<T>, intervalMs: number, subscriberId: string) => {
      const record = (cache.current[key] ??= createRecord<T>(fetcher));
      record.fetcher = fetcher as Fetcher<unknown>;
      record.subscribers.add(subscriberId);

      // If a timer already exists, don't create a duplicate.
      if (record.timer === null) {
        const tick = () => {
          void fetchEndpoint(key, fetcher);
        };
        // Fetch immediately on first subscriber.
        tick();
        record.timer = setInterval(tick, Math.max(intervalMs, 500));
      }
      bumpVersion();
    },
    [fetchEndpoint, bumpVersion],
  );

  const unsubscribe = useCallback(
    (key: string, subscriberId: string) => {
      const record = cache.current[key];
      if (!record) return;
      record.subscribers.delete(subscriberId);

      // Automatic cleanup: stop the timer when the last subscriber leaves.
      if (record.subscribers.size === 0 && record.timer !== null) {
        clearInterval(record.timer);
        record.timer = null;
      }
      bumpVersion();
    },
    [bumpVersion],
  );

  const invalidate = useCallback(
    (key: string) => {
      const record = cache.current[key];
      if (!record || !record.fetcher) return;
      void fetchEndpoint(key, record.fetcher);
    },
    [fetchEndpoint],
  );

  const snapshot = useCallback(() => {
    const result: Record<string, unknown> = {};
    for (const [key, record] of Object.entries(cache.current)) {
      result[key] = {
        hasData: record.data !== null,
        loading: record.loading,
        error: record.error,
        lastUpdatedAt: record.lastUpdatedAt,
        subscriberCount: record.subscribers.size,
        fetchCount: record.fetchCount,
        active: record.timer !== null,
      };
    }
    return result;
  }, []);

  const contextValue = useMemo<PollingCacheContextValue>(
    () => ({ subscribe, unsubscribe, invalidate, snapshot }),
    [subscribe, unsubscribe, invalidate, snapshot],
  );

  return (
    <PollingCacheContext.Provider value={contextValue}>
      {children}
    </PollingCacheContext.Provider>
  );
}

/** Access the shared polling cache context. */
export function usePollingCacheContext(): PollingCacheContextValue {
  const ctx = useContext(PollingCacheContext);
  if (!ctx) {
    throw new Error(
      "usePollingCacheContext must be used within a <PollingCacheProvider>",
    );
  }
  return ctx;
}

/**
 * Shared polling hook — single timer per endpoint, shared cached state.
 *
 * Usage:
 *   const { data, loading, error } = usePollingCache("/api/v1/market/vix", fetchVix, 2000);
 *
 * The first consumer to call this hook triggers the request. Subsequent
 * consumers with the same `key` reuse the cached response and do NOT
 * create additional timers or network requests. When all consumers
 * unmount, the timer stops (automatic cleanup).
 */
export function usePollingCache<T>(
  key: string,
  fetcher: Fetcher<T>,
  intervalMs: number,
): { data: T | null; loading: boolean; error: string | null; invalidate: () => void } {
  const ctx = usePollingCacheContext();
  const [data, setData] = useState<T | null>(() => {
    const record = cacheRef[key];
    return (record?.data as T | null) ?? null;
  });
  const [loading, setLoading] = useState<boolean>(() => {
    const record = cacheRef[key];
    return record?.loading ?? false;
  });
  const [error, setError] = useState<string | null>(() => {
    const record = cacheRef[key];
    return record?.error ?? null;
  });

  // Stable subscriber id per hook instance.
  const subscriberIdRef = useRef<string>(nextId());
  const subscriberId = subscriberIdRef.current;

  // Keep the latest fetcher in a ref (avoid stale closures).
  const fetcherRef = useRef<Fetcher<T>>(fetcher);
  fetcherRef.current = fetcher;

  // Subscribe on mount / unsubscribe on unmount.
  React.useEffect(() => {
    ctx.subscribe(key, fetcherRef.current, intervalMs, subscriberId);
    return () => {
      ctx.unsubscribe(key, subscriberId);
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [key, intervalMs]);

  // Poll the shared cache version to reflect provider state changes.
  React.useEffect(() => {
    const iv = setInterval(() => {
      const record = cacheRef[key];
      if (!record) return;
      setData((record.data as T | null) ?? null);
      setLoading(record.loading);
      setError(record.error ?? null);
    }, 250);
    return () => clearInterval(iv);
  }, [key]);

  const invalidate = useCallback(() => {
    ctx.invalidate(key);
  }, [ctx, key]);

  return { data, loading, error, invalidate };
}

/** Expose the raw cache for observability / debug endpoints. */
export function getPollingCacheSnapshot(): Record<string, unknown> {
  const result: Record<string, unknown> = {};
  for (const [key, record] of Object.entries(cacheRef)) {
    result[key] = {
      hasData: record.data !== null,
      loading: record.loading,
      error: record.error,
      lastUpdatedAt: record.lastUpdatedAt,
      subscriberCount: record.subscribers.size,
      fetchCount: record.fetchCount,
      active: record.timer !== null,
    };
  }
  return result;
}

