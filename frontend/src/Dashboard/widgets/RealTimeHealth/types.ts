/**
 * RealTimeHealth widget types — maps to GET /api/v1/monitoring/runtime
 * and GET /api/v1/monitoring/health.
 */

export interface MonitoringRuntime {
  status: string;
  timestamp: string;
  application: {
    status: string;
    runningSince: string | null;
    version: string;
    mode: string;
    serviceCount: number;
    runningServiceCount: number;
    initializedServiceCount: number;
  };
  resources: {
    memoryUsageMb: number;
    cpuPercent: number;
    threads: number;
    openConnections: number;
    gcCollections: number;
  };
  services: Record<string, Record<string, unknown>>;
}

export interface PlatformHealth {
  status: string;
  timestamp: string;
  overall: { status: string; color: string; score: number };
  runtime: { status: string; color: string };
  broker: { status: string; color: string };
  feed: { status: string; color: string };
  scheduler: { status: string; color: string };
  eventBus: { status: string; color: string };
  learning: { status: string; color: string };
  database: { status: string; color: string };
  latency: { status: string; color: string; currentMs?: number | null; samples?: number };
  cpu: { value: string; status: string; color: string };
  memory: { value: string; status: string; color: string };
  uptime: { value: string; status: string; color: string };
  errorCount: number;
}
