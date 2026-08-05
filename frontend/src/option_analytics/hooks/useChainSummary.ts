import { usePollingWithParams } from "./usePollingWithParams";
import { getChainSummary } from "../services/optionAnalyticsApi";
import type { ChainSummaryResponse } from "../types/analytics";

const DEFAULT: ChainSummaryResponse = {
  instrument: "", expiry: "", spot: 0, atm: 0, pcr: 0, maxPain: 0, iv: 0,
  marketBias: "", oiTrend: "", gammaBias: "", volume: 0, putCallVolume: 0, updatedAt: "",
};

export function useChainSummary() {
  return usePollingWithParams(getChainSummary, 500, DEFAULT);
}
