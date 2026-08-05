import { usePollingWithParams } from "./usePollingWithParams";
import { getGreeks } from "../services/optionAnalyticsApi";
import type { GreeksResponse } from "../types/greeks";

const DEFAULT: GreeksResponse = { instrument: "", expiry: "", greeks: [], updatedAt: "" };

export function useGreeks() {
  return usePollingWithParams(getGreeks, 1000, DEFAULT);
}
