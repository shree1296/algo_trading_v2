/**
 * CapitalStatus widget types — maps to GET /api/v2/portfolio/capital
 * (map_capital) and GET /api/v1/dashboard/header (DashboardHeaderResponse).
 */

export interface PortfolioCapital {
  totalCapital: number | null;
  availableCapital: number | null;
  usedMargin: number | null;
  reservedMargin: number;
  cash: number | null;
  openRisk: number | null;
  sectorAllocation: Record<string, number>;
  strategyAllocation: Record<string, number>;
  instrumentAllocation: Record<string, number>;
  /**
   * Capital Efficiency — Layer 19 CapitalEngine output (capital_allocation_percent).
   * Only present when calculationStatus === 'SUCCESS'. The frontend NEVER
   * derives this from allocated/available.
   */
  capitalEfficiency?: number | null;
  calculationStatus?: string | null;
  lastUpdated?: string | null;
  updatedAt: string | null;
}

export interface DashboardHeaderInfo {
  capital: number | null;
  dailyPnL: number | null;
  availableMargin: number | null;
  marketStatus: string;
  nifty: number | null;
  bankNifty: number | null;
  sensex: number | null;
  finnifty: number | null;
  midcpnifty: number | null;
  bankex: number | null;
  aiVersion: string | null;
  brokerStatus: string | null;
  latencyMs: number;
  currentTime: string;
  feedStatus: string;
  dataSource: string;
  quoteTimestamp: string | null;
  marketOpen: boolean;
  snapshotSource?: string | null;
}
