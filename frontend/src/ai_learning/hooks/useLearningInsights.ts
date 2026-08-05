import { useLearningPolling } from "./useLearningPolling";
import { getLearningInsights } from "../services/learningApi";
import type { LearningInsightsResponse } from "../types/learning";

const DEFAULT: LearningInsightsResponse = {
  modelVersion: "", todayLearning: "", currentRecommendation: "",
  summary: "", confidence: 0, factors: [], updatedAt: "",
};

export function useLearningInsights() {
  return useLearningPolling(getLearningInsights, 10000, DEFAULT);
}
