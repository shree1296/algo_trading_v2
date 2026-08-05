/**
 * ===============================================================
 * useHeaderMetrics — Composite hook for config-driven header
 * ===============================================================
 *
 * Combines data from multiple independent sources into a single
 * map of metric values. Each data source has its own loading,
 * error, and disconnected state — one slow service does not
 * block the others.
 *
 * Data Sources:
 *   - dashboard     : useDashboard (capital, P&L, margin, time)
 *   - broker        : useBrokerStatus (connection label)
 *   - marketStream  : useMarketStream (NIFTY, BANKNIFTY, SENSEX, FINNIFTY, MIDCPNIFTY, BANKEX ticks)
 *   - marketConnection: useMarketStreamConnection (status, latency)
 *   - ai            : useDashboard (aiVersion)
 *
 * ===============================================================
 */

import { useMemo } from "react";
import { useDashboard } from "../../../dashboard_v2/Hooks/useDashboard";
import { useBrokerStatus } from "../../../dashboard_v2/Hooks/useBrokerStatus";
import { useMarketStreamTick, useMarketStreamConnection } from "../../../shared/hooks/useMarketStream";
import { useWebSocketStatus } from "../../../monitoring/hooks/useWebSocketStatus";
import { HEADER_METRICS, type HeaderMetricDef } from "./metrics";

// ── State per data source ────────────────────────────────────────

export interface DataSourceState {
  isLoading: boolean;
  error: string | null;
  isConnected: boolean;
}

export interface HeaderMetricsResult {
  /** Resolved values keyed by metric id. */
  values: Record<string, string | number | null>;
  /** Loading/error state per data source. */
  sources: Record<string, DataSourceState>;
  /** Whether ANY source is currently loading (initial mount). */
  anyLoading: boolean;
  /** Whether ALL sources are in error state. */
  allError: boolean;
}

/**
 * Format a value based on the metric's configured formatter.
 */
function formatMetricValue(
  raw: unknown,
  def: HeaderMetricDef,
): string | number | null {
  if (raw === null || raw === undefined) return null;

  switch (def.formatter) {
    case "rupee": {
      const n = Number(raw);
      return isNaN(n) ? null : n;
    }
    case "percentage": {
      const n = Number(raw);
      return isNaN(n) ? null : n;
    }
    case "ms": {
      const n = Number(raw);
      return isNaN(n) ? null : n;
    }
    case "string":
    default:
      return String(raw);
  }
}

/**
 * Resolve a metric value from its configured data source.
 */
function resolveMetric(
  def: HeaderMetricDef,
  dashboard: any,
  broker: any,
  tick: any,
  connection: any,
  websocketStatus: any,
): string | number | null {
  switch (def.dataSource) {
    case "dashboard": {
      const raw = dashboard?.[def.dataKey];
      return formatMetricValue(raw, def);
    }
    case "broker": {
      if (def.dataKey === "connectionLabel") {
        const isConn = broker?.isConnected ?? false;
        const session = broker?.sessionValid ?? false;
        if (!isConn) return "Disconnected";
        if (!session) return "Session Expired";
        return "Connected";
      }
      const raw = broker?.status?.[def.dataKey];
      return formatMetricValue(raw, def);
    }
    case "marketStream": {
      if (def.dataKey === "ltp") {
        // tick is already the per-symbol tick from tickMap[def.id]
        return tick?.ltp ?? null;
      }
      const raw = tick?.[def.dataKey];
      return formatMetricValue(raw, def);
    }
    case "marketConnection": {
      // ── Single Source of Truth for Market Status ──────────────
      if (def.dataKey === "marketStatus") {
        // Backend already provides the correct composite status
        return formatMetricValue(dashboard?.marketStatus, def);
      }

      if (def.dataKey === "latencyMs") {
        return connection?.latencyMs ?? null;
      }

      // ── Feed status uses the requested 3-state contract: LIVE / DEGRADED / DISCONNECTED ──────────
      if (def.dataKey === "feedStatus") {
        if (!websocketStatus?.connected) return "DISCONNECTED";

        const hasLiveData = Boolean(
          websocketStatus?.lastTickTimestamp ||
          Number(websocketStatus?.messagesPerSec ?? 0) > 0 ||
          Number(websocketStatus?.subscriptionCount ?? 0) > 0
        );

        return hasLiveData ? "LIVE" : "DEGRADED";
      }

      return formatMetricValue(connection?.[def.dataKey], def);
    }
    case "ai": {
      const raw = dashboard?.aiVersion;
      return formatMetricValue(raw, def);
    }
    default:
      return null;
  }
}

/**
 * Derive a display color class for a metric based on its value and status.
 */
export function deriveMetricColor(
  def: HeaderMetricDef,
  value: string | number | null,
  source: DataSourceState,
): string {
  // Not connected → red
  if (!source.isConnected) return "text-red-400";

  // Error → red
  if (source.error) return "text-red-400";

  // Loading → slate/dim
  if (source.isLoading && value === null) return "text-slate-600";

  // No value → slate
  if (value === null || value === undefined) return "text-slate-500";

  // P&L coloring
  if (def.dataKey === "dailyPnL") {
    const n = Number(value);
    if (!isNaN(n)) return n >= 0 ? "text-emerald-400" : "text-red-400";
  }

  // Broker connection coloring
  if (def.dataKey === "connectionLabel" || def.dataKey === "brokerStatus") {
    const s = String(value).toLowerCase();
    if (s.includes("connected")) return "text-emerald-400";
    if (s.includes("disconnect") || s.includes("down") || s.includes("offline")) return "text-red-400";
    if (s.includes("expir")) return "text-amber-400";
    return "text-amber-400";
  }

  // Market status coloring (LIVE / CLOSED / DEGRADED / OFFLINE)
  if (def.dataKey === "marketStatus") {
    const s = String(value).toLowerCase();
    if (s === "live") return "text-emerald-400";
    if (s === "closed") return "text-amber-400";
    if (s === "degraded") return "text-orange-400";
    if (s === "offline") return "text-red-400";
    return "text-amber-400";
  }

  // Feed status coloring (LIVE / DEGRADED / DISCONNECTED)
  if (def.dataKey === "feedStatus") {
    const s = String(value).toLowerCase();
    if (s === "live") return "text-emerald-400";
    if (s === "degraded") return "text-orange-400";
    if (s === "disconnected" || s === "offline") return "text-red-400";
    return "text-amber-400";
  }

  // Latency coloring
  if (def.dataKey === "latencyMs") {
    const n = Number(value);
    if (!isNaN(n)) {
      if (n < 50) return "text-emerald-400";
      if (n < 100) return "text-amber-400";
      return "text-red-400";
    }
  }

  // Default
  return "text-slate-200";
}

/**
 * Derive display string from metric value with formatter applied.
 */
export function renderMetricValue(
  value: string | number | null,
  def: HeaderMetricDef,
): string {
  if (value === null || value === undefined) return def.fallback ?? "--";

  switch (def.formatter) {
    case "rupee": {
      return `\u20B9${Number(value).toLocaleString("en-IN")}`;
    }
    case "percentage": {
      return `${Number(value).toFixed(2)}%`;
    }
    case "ms": {
      return `${Math.round(Number(value))} ms`;
    }
    default:
      return String(value);
  }
}

/**
 * Master hook: consumes all data sources and resolves all header metrics.
 */
export function useHeaderMetrics(): HeaderMetricsResult {
  // Independent data sources — each has its own loading/error lifecycle
  const dashboard = useDashboard();
  const broker = useBrokerStatus();

  // ── Explicit hooks for all six indices (React hooks cannot be called in loops) ──
  const niftyTick = useMarketStreamTick("NIFTY");
  const bankniftyTick = useMarketStreamTick("BANKNIFTY");
  const finniftyTick = useMarketStreamTick("FINNIFTY");
  const midcpTick = useMarketStreamTick("MIDCPNIFTY");
  const sensexTick = useMarketStreamTick("SENSEX");
  const bankexTick = useMarketStreamTick("BANKEX");

  const connection = useMarketStreamConnection();
  const websocketStatus = useWebSocketStatus();

  // Map symbols to their ticks for lookup by metric dataKey
  const tickMap: Record<string, any> = {
    nifty: niftyTick,
    bankNifty: bankniftyTick,
    finNifty: finniftyTick,
    midcpNifty: midcpTick,
    sensex: sensexTick,
    bankex: bankexTick,
  };
  const hasMarketTicks = Object.values(tickMap).some(Boolean);

  // Derive data source states
  const sources: Record<string, DataSourceState> = {
    dashboard: {
      isLoading: dashboard.isLoading,
      error: dashboard.error,
      isConnected: !dashboard.error,
    },
    broker: {
      isLoading: broker.loading,
      error: broker.error,
      isConnected: !broker.error && broker.isConnected,
    },
    marketStream: {
      isLoading: false,
      error: null,
      isConnected: connection.isConnected || hasMarketTicks,
    },
    marketConnection: {
      isLoading: websocketStatus.loading,
      error: websocketStatus.error,
      isConnected: websocketStatus.data.connected || connection.isConnected || hasMarketTicks,
    },
    ai: {
      isLoading: dashboard.isLoading,
      error: dashboard.error,
      isConnected: !dashboard.error,
    },
  };

  // Resolve every metric
  const values = useMemo<Record<string, string | number | null>>(() => {
    const result: Record<string, string | number | null> = {};

    for (const def of HEADER_METRICS) {
      const tick = tickMap[def.id as keyof typeof tickMap] ?? null;
      result[def.id] = resolveMetric(def, dashboard.data, {
        isConnected: broker.isConnected,
        sessionValid: broker.sessionValid,
        status: broker.status,
      }, tick, {
        isConnected: connection.isConnected,
        hasMarketTicks,
        latencyMs: connection.latencyMs,
        ticksReceived: connection.ticksReceived,
      }, websocketStatus.data);
    }

    return result;
  }, [dashboard.data, broker.isConnected, broker.sessionValid, broker.status,
      niftyTick, bankniftyTick, finniftyTick, midcpTick, sensexTick, bankexTick,
      hasMarketTicks, connection.isConnected, connection.latencyMs, connection.ticksReceived,
      websocketStatus.data, websocketStatus.loading, websocketStatus.error]);

  const anyLoading = dashboard.isLoading || broker.loading;
  const allError = !!dashboard.error && !!broker.error;

  return {
    values,
    sources,
    anyLoading,
    allError,
  };
}