export interface DashboardSummary {
  totalOpportunities: number;
  tradable: number;
  watchlist: number;
  averageConfidence: number;
  averageEV: number;
  marketBias: string;
  activeStrategies: number;
}

export interface DashboardState {
  summary: DashboardSummary;
  loading: boolean;
  error: Error | null;
}
