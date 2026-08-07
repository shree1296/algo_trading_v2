import { usePolling, type UsePollingResult } from "../../../shared/hooks/usePolling";

export type WidgetDataResult<T> = UsePollingResult<T>;

/**
 * Thin wrapper around the shared polling hook.
 *
 * Keeps each widget's data-fetch lifecycle identical:
 *   - loading / success / error states
 *   - deduped fetch-on-mount
 *   - subscribes to the global dashboard refresh event
 *
 * Widget hooks only retrieve data — no formatting, no business logic.
 */
export function useWidgetData<T>(
  fetcher: () => Promise<T>,
  errorMessage: string,
): WidgetDataResult<T> {
  return usePolling<T>(fetcher, {
    initialLoading: true,
    errorMessage,
    cacheKey: fetcher.name || errorMessage,
  });
}
