import { useLearningPolling } from "./useLearningPolling";
import { getFeatureImportance } from "../services/learningApi";
import type { FeatureImportanceResponse } from "../types/feature";

const DEFAULT: FeatureImportanceResponse = { features: [], totalCount: 0, updatedAt: "" };

export function useFeatureImportance() {
  return useLearningPolling(getFeatureImportance, 10000, DEFAULT);
}
