export interface LatencyStats {
  current: number | null;
  avg: number | null;
  p95: number | null;
  p99: number | null;
  max: number | null;
  min: number | null;
}

export interface LatencyMetricsResponse {
  status: string;
  timestamp: string;
  feed: LatencyStats;
  analytics: LatencyStats;
  scanner: LatencyStats;
  probability: LatencyStats;
  signal: LatencyStats;
  execution: LatencyStats;
  dashboard: LatencyStats;
  total: LatencyStats;
}
