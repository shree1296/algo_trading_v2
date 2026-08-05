export interface ScheduledJob {
  name: string;
  lastRun: string | null;
  nextRun: string | null;
  duration: number | null;
  failures: number;
  retries: number;
  status: string;
}

export interface SchedulerResponse {
  status: string;
  timestamp: string;
  running: boolean;
  healthy: boolean;
  jobs: ScheduledJob[];
}
