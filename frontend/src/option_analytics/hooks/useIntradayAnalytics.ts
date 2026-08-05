import { usePollingWithParams } from "./usePollingWithParams";
import { getIntradayAnalytics } from "../services/optionAnalyticsApi";
import type { IntradayAnalyticsResponse } from "../types/analytics";

const DEFAULT: IntradayAnalyticsResponse = { instrument: "", expiry: "", oiTimeline: [], pcrTimeline: [], maxPainTimeline: [], ivTimeline: [], volumeTimeline: [], greeksTimeline: [], updatedAt: "" };

export function useIntradayAnalytics() {
  return usePollingWithParams(getIntradayAnalytics, 2000, DEFAULT);
}
