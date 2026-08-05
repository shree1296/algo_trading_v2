import { usePollingWithParams } from "./usePollingWithParams";
import { getIVSmile } from "../services/optionAnalyticsApi";
import type { IVSmileResponse } from "../types/iv";

const DEFAULT: IVSmileResponse = { instrument: "", expiry: "", currentIv: [], previousIv: [], atmIv: 0, skew: 0, smile: 0, termStructure: [], updatedAt: "" };

export function useIVSmile() {
  return usePollingWithParams(getIVSmile, 2000, DEFAULT);
}
