import { useBacktestPolling } from "./useBacktestPolling";
import { getBacktestStatus } from "../services/backtestApi";
import type { ExecutionStatusResponse } from "../types/backtest";

const DEFAULT: ExecutionStatusResponse = {
  runId: "", status: "Queued", progress: 0, elapsedTime: "", remainingTime: "",
  tradesProcessed: 0, currentDate: "", errors: [], warnings: [],
};

export function useBacktestExecution(enabled: boolean = true) {
  return useBacktestPolling(getBacktestStatus, 1000, DEFAULT, enabled);
}

