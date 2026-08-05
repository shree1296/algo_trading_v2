import { usePortfolioPolling } from "./usePortfolioPolling";
import { getPortfolioRisk } from "../services/portfolioApi";
import type { PortfolioRiskResponse } from "../types/risk";

const DEFAULT: PortfolioRiskResponse = {
  portfolioHeat: null, netDelta: 0, netGamma: 0, netTheta: 0, netVega: 0,
  exposure: null, correlation: null, diversification: null,
  concentrationRisk: null, updatedAt: "",
};

export function usePortfolioRisk() {
  return usePortfolioPolling(getPortfolioRisk, 1000, DEFAULT);
}

