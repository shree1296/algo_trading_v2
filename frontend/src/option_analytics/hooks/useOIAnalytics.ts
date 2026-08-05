import { usePollingWithParams } from "./usePollingWithParams";
import { getOIAnalytics } from "../services/optionAnalyticsApi";
import type { OIAnalyticsResponse } from "../types/oi";

const DEFAULT: OIAnalyticsResponse = { instrument: "", expiry: "", highestCallOi: 0, highestCallOiStrike: 0, highestPutOi: 0, highestPutOiStrike: 0, oiConcentration: 0, support: 0, resistance: 0, writing: "", unwinding: "", freshBuildUp: "", strikeRanking: [], updatedAt: "" };

export function useOIAnalytics() {
  return usePollingWithParams(getOIAnalytics, 1000, DEFAULT);
}
