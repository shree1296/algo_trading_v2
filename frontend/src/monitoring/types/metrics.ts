export interface CpuMetrics {
  percent: number;
  perCore: number[];
  status: string;
}

export interface MemoryMetrics {
  percent: number;
  totalGb: number;
  usedGb: number;
  availableGb: number;
  status: string;
}

export interface DiskMetrics {
  percent: number;
  totalGb: number;
  usedGb: number;
  freeGb: number;
  status: string;
}

export interface NetworkMetrics {
  bytesSentMb: number;
  bytesReceivedMb: number;
  packetsSent: number;
  packetsReceived: number;
}

export interface ProcessMetrics {
  threads: number;
  openFiles: number;
  quoteCount: number;
}

export interface DatabaseMetrics {
  status: string;
  connections: number;
  responseTimeMs: number | null;
}

export interface CacheMetrics {
  status: string;
  size: number;
  hitRate: number | null;
}

export interface QueueMetrics {
  depth: number;
  status: string;
}

export interface SystemMetricsResponse {
  status: string;
  timestamp: string;
  cpu: CpuMetrics;
  memory: MemoryMetrics;
  disk: DiskMetrics;
  network: NetworkMetrics;
  process: ProcessMetrics;
  database: DatabaseMetrics;
  cache: CacheMetrics;
  queue: QueueMetrics;
}
