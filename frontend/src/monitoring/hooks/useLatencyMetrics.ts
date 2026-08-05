import { usePolling } from "./usePolling";
import { getLatencyMetrics } from "../services/monitoringApi";
import type { LatencyMetricsResponse } from "../types/latency";

const DEFAULT: LatencyMetricsResponse = {
  status: "", timestamp: "",
  feed: { current: null, avg: null, p95: null, p99: null, max: null, min: null },
  analytics: { current: null, avg: null, p95: null, p99: null, max: null, min: null },
  scanner: { current: null, avg: null, p95: null, p99: null, max: null, min: null },
  probability: { current: null, avg: null, p95: null, p99: null, max: null, min: null },
  signal: { current: null, avg: null, p95: null, p99: null, max: null, min: null },
  execution: { current: null, avg: null, p95: null, p99: null, max: null, min: null },
  dashboard: { current: null, avg: null, p95: null, p99: null, max: null, min: null },
  total: { current: null, avg: null, p95: null, p99: null, max: null, min: null },
};

export function useLatencyMetrics() {
  return usePolling(getLatencyMetrics, 1000, DEFAULT);
}
