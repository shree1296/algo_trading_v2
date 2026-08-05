/**
 * ===============================================================
 * HEADER_METRICS — Configuration-driven header metric definitions
 * Layer: AppShell / Header
 * ===============================================================
 *
 * Defines every metric displayed in the GlobalHeader.
 * No hardcoded labels — everything is driven by this config.
 *
 * Each metric specifies:
 *   - id         : unique key
 *   - label      : display label (uppercase)
 *   - section    : "left" | "center" | "right"
 *   - dataSource : which data source provides the value
 *   - dataKey    : key to extract from the data source payload
 *   - formatter  : optional display formatter (rupee, percentage, etc.)
 *   - fallback   : placeholder when value is null/undefined
 *   - statusKey  : optional key to derive color/warning state
 *
 * Data sources map:
 *   "dashboard"  → useDashboard() → MarketStatusPayload
 *   "broker"     → useBrokerStatus() → BrokerConnectionStatus
 *   "marketStream" → useMarketStreamTick() → MarketTick
 *   "marketConnection" → useMarketStreamConnection()
 * ===============================================================
 */

export interface HeaderMetricDef {
  id: string;
  label: string;
  section: "left" | "center" | "right";
  dataSource: "dashboard" | "broker" | "marketStream" | "marketConnection" | "ai";
  dataKey: string;
  formatter?: "rupee" | "percentage" | "ms" | "string";
  fallback?: string;
  /** Derive value color from data health. */
  colorFromStatus?: boolean;
}

export interface HeaderSectionDef {
  section: "left" | "center" | "right";
  label?: string;
  metrics: HeaderMetricDef[];
}

/**
 * Master header metrics configuration.
 * Add/remove/reorder metrics here — no JSX changes needed.
 */
export const HEADER_METRICS: HeaderMetricDef[] = [
  // ── LEFT: Portfolio & Account Health ──────────────────────────
  {
    id: "capital",
    label: "Capital",
    section: "left",
    dataSource: "dashboard",
    dataKey: "capital",
    formatter: "rupee",
    fallback: "--",
  },
  {
    id: "dailyPnL",
    label: "Daily P&L",
    section: "left",
    dataSource: "dashboard",
    dataKey: "dailyPnL",
    formatter: "rupee",
    fallback: "--",
    colorFromStatus: true,
  },
  {
    id: "margin",
    label: "Margin",
    section: "left",
    dataSource: "dashboard",
    dataKey: "availableMargin",
    formatter: "rupee",
    fallback: "--",
  },

  // ── CENTER: Live Market Indices ──────────────────────────────
  {
    id: "marketStatus",
    label: "Market",
    section: "center",
    dataSource: "marketConnection",
    dataKey: "marketStatus",
    fallback: "OFFLINE",
    colorFromStatus: true,
  },
  {
    id: "nifty",
    label: "NIFTY",
    section: "center",
    dataSource: "marketStream",
    dataKey: "ltp",
    formatter: "string",
    fallback: "--",
  },
  {
    id: "bankNifty",
    label: "BANKNIFTY",
    section: "center",
    dataSource: "marketStream",
    dataKey: "ltp",
    formatter: "string",
    fallback: "--",
  },
  // ── NEW: Use dashboard for these indices ──────────────────────
  {
    id: "sensex",
    label: "SENSEX",
    section: "center",
    dataSource: "dashboard",
    dataKey: "sensex",
    fallback: "--",
  },
  {
    id: "finNifty",
    label: "FINNIFTY",
    section: "center",
    dataSource: "dashboard",
    dataKey: "finnifty",
    fallback: "--",
  },
  {
    id: "midcpNifty",
    label: "MIDCPNIFTY",
    section: "center",
    dataSource: "dashboard",
    dataKey: "midcpnifty",
    fallback: "--",
  },
  {
    id: "bankex",
    label: "BANKEX",
    section: "center",
    dataSource: "dashboard",
    dataKey: "bankex",
    fallback: "--",
  },

  // ── RIGHT: System & Infrastructure ──────────────────────────
  {
    id: "aiVersion",
    label: "AI",
    section: "right",
    dataSource: "ai",
    dataKey: "version",
    fallback: "--",
  },
  {
    id: "brokerStatus",
    label: "Broker",
    section: "right",
    dataSource: "broker",
    dataKey: "connectionLabel",
    fallback: "DOWN",
    colorFromStatus: true,
  },
  {
    id: "feedStatus",
    label: "Feed",
    section: "right",
    dataSource: "marketConnection",
    dataKey: "feedStatus",
    fallback: "OFFLINE",
    colorFromStatus: true,
  },
  {
    id: "latencyMs",
    label: "Latency",
    section: "right",
    dataSource: "marketConnection",
    dataKey: "latencyMs",
    formatter: "ms",
    fallback: "--",
  },
  {
    id: "currentTime",
    label: "Time",
    section: "right",
    dataSource: "dashboard",
    dataKey: "currentTime",
    fallback: "--",
  },
];

/**
 * Get all hardcoded metric labels as a set for validation.
 */
export function getMetricLabels(): string[] {
  return HEADER_METRICS.map((m) => m.label);
}