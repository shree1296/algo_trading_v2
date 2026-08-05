export interface CapitalAllocationResponse {
  totalCapital: number | null;
  availableCapital: number | null;
  usedMargin: number | null;
  reservedMargin: number;
  cash: number | null;
  openRisk: number | null;
  sectorAllocation: Record<string, number>;
  strategyAllocation: Record<string, number>;
  instrumentAllocation: Record<string, number>;
  updatedAt: string;
}

