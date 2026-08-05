import { usePollingWithParams } from "./usePollingWithParams";
import { getOptionInsights } from "../services/optionAnalyticsApi";
import type { OptionInsightsResponse } from "../types/analytics";

const DEFAULT: OptionInsightsResponse = { instrument: "", expiry: "", bias: "", summary: "", expectedMove: "", confidence: 0, factors: [], updatedAt: "" };

export function useOptionInsights() {
  return usePollingWithParams(getOptionInsights, 2000, DEFAULT);
}
