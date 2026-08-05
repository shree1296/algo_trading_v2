export interface RuntimeServiceDetail {
  running: boolean;
  initialized: boolean;
  healthy: string;
  uptime: number | null;
  lastError: string | null;
  restartCount: number;
}

export interface RuntimeHealthResponse {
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
  services: Record<string, RuntimeServiceDetail>;
}
