import { usePortfolioPolling } from "./usePortfolioPolling";
import { getCapitalAllocation } from "../services/portfolioApi";
import type { CapitalAllocationResponse } from "../types/capital";

const DEFAULT: CapitalAllocationResponse = {
  totalCapital: null, availableCapital: null, usedMargin: null,
  reservedMargin: 0, cash: null, openRisk: null,
  sectorAllocation: {}, strategyAllocation: {}, instrumentAllocation: {},
  updatedAt: "",
};

export function useCapitalAllocation() {
  return usePortfolioPolling(getCapitalAllocation, 2000, DEFAULT);
}

