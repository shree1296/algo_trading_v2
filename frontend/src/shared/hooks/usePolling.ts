/**
 * ===============================================================
 * usePolling<T> — generic polling primitive for shared hooks
 * ===============================================================
 *
 * Encapsulates the common polling lifecycle pattern shared by all
 * dashboard REST hooks:
 *
 *   - async fetch on mount
 *   - loading / error state management
 *   - mounted-guard cancellation
 *   - refresh event subscription (from DashboardRefreshManager)
 *   - optional enable / disable
 *   - shared cache and in-flight deduplication across hook instances
 *
 * Usage:
 *
 *   const { data, isLoading, error, refresh } = usePolling(getDashboardHeader);
 *
 *   const { data, ... } = usePolling(getDashboardAnalytics, {
 *     initialLoading: false,
 *     errorMessage: "Analytics unavailable",
 *     enabled: isAuthenticated,
 *   });
 *
 * ===============================================================
 */

import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { DASHBOARD_REFRESH_EVENT } from "./useDashboardRefreshManager";

export type PollStatus = "idle" | "loading" | "success" | "error";

export interface UsePollingOptions {
  /** Start in loading state. Default true. */
  initialLoading?: boolean;
  /** Custom error message prefix. Default "Failed to load data". */
  errorMessage?: string;
  /** Custom refresh event name. Default DASHBOARD_REFRESH_EVENT. */
  refreshEvent?: string;
  /** Disable polling (e.g. market closed, not authenticated). Default true. */
  enabled?: boolean;
  /** Explicit cache key for shared polling state across components. */
  cacheKey?: string;
}

export interface UsePollingResult<T> {
  data: T | null;
  isLoading: boolean;
  isRefreshing: boolean;
  error: string | null;
  status: PollStatus;
  /** Manually trigger a refresh. */
  refresh: () => void;
}

interface PollCacheEntry<T> {
  data: T | null;
  status: PollStatus;
  error: string | null;
  isRefreshing: boolean;
  promise: Promise<T> | null;
}

const pollingCache = new Map<string, PollCacheEntry<unknown>>();
const pollingListeners = new Map<string, Set<(entry: PollCacheEntry<unknown>) => void>>();

function getOrCreateCacheEntry<T>(cacheKey: string, initialLoading: boolean): PollCacheEntry<T> {
  const existing = pollingCache.get(cacheKey) as PollCacheEntry<T> | undefined;
  if (existing) {
    return existing;
  }

  const entry: PollCacheEntry<T> = {
    data: null,
    status: initialLoading ? "loading" : "idle",
    error: null,
    isRefreshing: false,
    promise: null,
  };
  pollingCache.set(cacheKey, entry);
  return entry;
}

function notifyCacheListeners(cacheKey: string, entry: PollCacheEntry<unknown>) {
  const listeners = pollingListeners.get(cacheKey);
  if (!listeners) return;
  for (const listener of listeners) {
    listener(entry);
  }
}

export function usePolling<T>(
  fetcher: () => Promise<T>,
  options: UsePollingOptions = {},
): UsePollingResult<T> {
  const {
    initialLoading = true,
    errorMessage = "Failed to load data",
    refreshEvent = DASHBOARD_REFRESH_EVENT,
    enabled = true,
    cacheKey: explicitCacheKey,
  } = options;

  const cacheKey = explicitCacheKey ?? (fetcher.name || "polling");
  const [data, setData] = useState<T | null>(() => getOrCreateCacheEntry<T>(cacheKey, initialLoading).data);
  const [status, setStatus] = useState<PollStatus>(() => getOrCreateCacheEntry<T>(cacheKey, initialLoading).status);
  const [error, setError] = useState<string | null>(() => getOrCreateCacheEntry<T>(cacheKey, initialLoading).error);
  const [isRefreshing, setIsRefreshing] = useState(() => getOrCreateCacheEntry<T>(cacheKey, initialLoading).isRefreshing);
  const isMountedRef = useRef(true);
  const fetcherRef = useRef(fetcher);
  const inflightRequestIdRef = useRef(0);
  const cacheEntryRef = useRef<PollCacheEntry<T> | null>(null);
  fetcherRef.current = fetcher;

  const syncFromEntry = useCallback((entry: PollCacheEntry<T>) => {
    setData(entry.data);
    setStatus(entry.status);
    setError(entry.error);
    setIsRefreshing(entry.isRefreshing);
  }, []);

  useEffect(() => {
    const entry = getOrCreateCacheEntry<T>(cacheKey, initialLoading);
    cacheEntryRef.current = entry;
    const listener = (nextEntry: PollCacheEntry<unknown>) => {
      syncFromEntry(nextEntry as PollCacheEntry<T>);
    };
    const listeners = pollingListeners.get(cacheKey) ?? new Set<(entry: PollCacheEntry<unknown>) => void>();
    listeners.add(listener);
    pollingListeners.set(cacheKey, listeners);
    syncFromEntry(entry);

    return () => {
      listeners.delete(listener);
      if (!listeners.size) {
        pollingListeners.delete(cacheKey);
      }
    };
  }, [cacheKey, initialLoading, syncFromEntry]);

  const load = useCallback(async (force = false) => {
    if (!enabled) return;

    const entry = getOrCreateCacheEntry<T>(cacheKey, initialLoading);
    cacheEntryRef.current = entry;

    if (!force && entry.status === "success" && entry.data != null) {
      syncFromEntry(entry);
      return entry.data;
    }

    if (!force && entry.promise) {
      return entry.promise;
    }

    const hasExistingData = entry.data != null;
    const requestId = ++inflightRequestIdRef.current;
    if (hasExistingData) {
      entry.isRefreshing = true;
      setIsRefreshing(true);
    } else {
      entry.status = "loading";
      setStatus("loading");
    }
    entry.error = null;
    setError(null);
    notifyCacheListeners(cacheKey, entry);

let promise: Promise<T> | null = null;

    promise = (async () => {
      try {
        const result = await fetcherRef.current();
        if (!isMountedRef.current || inflightRequestIdRef.current !== requestId) {
          return result;
        }

        entry.data = result;
        entry.error = null;
        entry.status = "success";
        entry.isRefreshing = false;
        setData(result);
        setError(null);
        setStatus("success");
        setIsRefreshing(false);
        notifyCacheListeners(cacheKey, entry);
        return result;
      } catch (e: unknown) {
        if (!isMountedRef.current || inflightRequestIdRef.current !== requestId) {
          return null as T;
        }

        const msg = e instanceof Error ? e.message : String(e);
        entry.error = `${errorMessage}: ${msg}`;
        entry.status = hasExistingData ? "success" : "error";
        entry.isRefreshing = false;
        setError(entry.error);
        setStatus(entry.status);
        setIsRefreshing(false);
        notifyCacheListeners(cacheKey, entry);
        return null as T;
      } finally {
        if (entry.promise === promise) {
          entry.promise = null;
        }
      }
    })();

    entry.promise = promise;
    notifyCacheListeners(cacheKey, entry);
    return promise;
  }, [cacheKey, enabled, errorMessage, initialLoading, syncFromEntry]);

  // Fetch on mount
  useEffect(() => {
    isMountedRef.current = true;
    if (enabled) {
      load();
    }
    return () => {
      isMountedRef.current = false;
    };
  }, [enabled, load]);

  // Subscribe to refresh events
  useEffect(() => {
    const listener = () => load(true);
    window.addEventListener(refreshEvent, listener);
    return () => {
      window.removeEventListener(refreshEvent, listener);
    };
  }, [load, refreshEvent]);

  return useMemo(
    () => ({
      data,
      isLoading: status === "loading",
      isRefreshing,
      error,
      status,
      refresh: () => load(true),
    }),
    [data, error, isRefreshing, load, status],
  );
}
