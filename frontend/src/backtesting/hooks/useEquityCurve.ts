import { useBacktestPolling } from "./useBacktestPolling";
import { getEquityCurve } from "../services/backtestApi";
import type { EquityCurveResponse } from "../types/metrics";

const DEFAULT: EquityCurveResponse = { runId: "", points: [] };

export function useEquityCurve() {
  return useBacktestPolling(getEquityCurve, 3000, DEFAULT);
}

