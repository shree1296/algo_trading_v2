import { useLearningPolling } from "./useLearningPolling";
import { getConfidenceCalibration } from "../services/learningApi";
import type { ConfidenceCalibrationResponse } from "../types/calibration";

const DEFAULT: ConfidenceCalibrationResponse = { calibration: [], overallCalibrationError: 0, overconfidenceBias: 0, underconfidenceBias: 0, updatedAt: "" };

export function useConfidenceCalibration() {
  return useLearningPolling(getConfidenceCalibration, 10000, DEFAULT);
}
