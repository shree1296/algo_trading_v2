import { usePolling } from "./usePolling";
import { getWebSocketStatus } from "../services/monitoringApi";
import type { WebSocketStatusResponse } from "../types/websocket";

export interface WebSocketStatusResult {
  data: WebSocketStatusResponse | null;
  loading: boolean;
  error: string | null;
}

/**
 * Shared websocket projection status hook.
 * Consumes GET /api/v1/monitoring/projection → `.websocket`.
 */
export function useWebSocketStatus(): WebSocketStatusResult {
  const { data, isLoading, error } = usePolling(getWebSocketStatus, {
    initialLoading: true,
    cacheKey: "monitoring:websocket",
    errorMessage: "Failed to load websocket status",
  });

  return { data, loading: isLoading, error };
}
