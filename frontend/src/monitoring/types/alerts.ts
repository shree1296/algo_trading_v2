export interface Alert {
  id: string;
  severity: "critical" | "warning" | "info";
  component: string;
  message: string;
  timestamp: string;
  acknowledged: boolean;
  resolved: boolean;
}

export interface AlertsResponse {
  status: string;
  timestamp: string;
  alerts: Alert[];
  critical: number;
  warnings: number;
  total: number;
}
