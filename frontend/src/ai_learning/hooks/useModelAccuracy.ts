import { useLearningPolling } from "./useLearningPolling";
import { getModelAccuracy } from "../services/learningApi";
import type { ModelAccuracyResponse } from "../types/accuracy";

const DEFAULT: ModelAccuracyResponse = {
  overallAccuracy: 0, accuracy7Day: 0, accuracy30Day: 0, bullAccuracy: 0, bearAccuracy: 0,
  neutralAccuracy: 0, predictionAccuracy: 0, executionAccuracy: 0,
  accuracyTrend: [], rollingAccuracy: [], versionComparison: [], updatedAt: "",
};

export function useModelAccuracy() {
  return useLearningPolling(getModelAccuracy, 10000, DEFAULT);
}
