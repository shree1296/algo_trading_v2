import { usePollingWithParams } from "./usePollingWithParams";
import { getPCRMaxPain } from "../services/optionAnalyticsApi";
import type { PCRMaxPainResponse } from "../types/pcr";

const DEFAULT: PCRMaxPainResponse = { instrument: "", expiry: "", pcr: 0, pcrTrend: "", pcrChange: 0, pcrSignal: "", maxPain: 0, maxPainPrevious: 0, maxPainDistance: 0, maxPainMovement: "", bias: "", interpretation: "", timeline: [], updatedAt: "" };

export function usePCRMaxPain() {
  return usePollingWithParams(getPCRMaxPain, 1000, DEFAULT);
}
