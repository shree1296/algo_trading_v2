import type { DashboardSummary, DashboardState } from '../types/dashboard.types';

const defaultSummary: DashboardSummary = {
  totalOpportunities: 0,
  tradable: 0,
  watchlist: 0,
  averageConfidence: 0,
  averageEV: 0,
  marketBias: 'Neutral',
  activeStrategies: 0,
};

export function useDashboard(): DashboardState {
  return {
    summary: defaultSummary,
    loading: false,
    error: null,
  };
}
