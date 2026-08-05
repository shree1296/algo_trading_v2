export interface LogEntry {
  timestamp: string;
  level: string;
  component: string;
  message: string;
  correlationId: string | null;
}

export interface LogsResponse {
  status: string;
  timestamp: string;
  logs: LogEntry[];
  total: number;
  limit: number;
}
