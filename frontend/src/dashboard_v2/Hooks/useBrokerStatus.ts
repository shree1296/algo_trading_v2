/**
 * ===============================================================
 * Broker Connection Status Hook
 * Layer 15 Dashboard V2
 * ===============================================================
 *
 * Responsible for:
 *
 * • Fetching broker connection status
 * • Refreshing automatically
 * • Exposing loading/error state
 * • Returning derived broker metrics
 *
 * ===============================================================
 */

import { getDashboardBrokerStatus } from "../Services/dashboardApi";
import { usePolling } from "./usePolling";

export function useBrokerStatus(_refreshInterval = 5000) {
  const { data, isLoading, error, refresh } = usePolling(
    getDashboardBrokerStatus,
  );

  const isConnected = data?.broker?.connected ?? false;
  const sessionValid = data?.session?.valid ?? false;
  const pendingOrders = data?.orders?.pending_count ?? 0;
  const rejectedOrders = data?.orders?.rejected_count ?? 0;
  const openPositions = data?.positions?.open_count ?? 0;
  const lastError = data?.errors?.last_error ?? null;
  const lastUpdated = data?.timestamp ?? "";

  // WS6 — Backend-owned execution fields (no frontend derivation)
  const totalOrders = data?.orders?.total_count ?? 0;
  const sellCount = data?.orders?.sell_count ?? null;
  const executionHealth = data?.orders?.execution_health ?? null;
  const todayOrders = data?.orders?.today_count ?? 0;
  const averageFillTimeMs = data?.performance?.average_fill_time_ms ?? null;

  return {
    status: data,
    loading: isLoading,
    error,
    refresh,
    lastUpdated,
    isConnected,
    sessionValid,
    pendingOrders,
    rejectedOrders,
    openPositions,
    lastError,
    // WS6 fields
    totalOrders,
    sellCount,
    executionHealth,
    todayOrders,
    averageFillTimeMs,
  };
}

export default useBrokerStatus;
