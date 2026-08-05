import { useLearningPolling } from "./useLearningPolling";
import { getLearningSummary } from "../services/learningApi";
import type { LearningSummaryResponse } from "../types/learning";

const DEFAULT: LearningSummaryResponse = {
  modelVersion: "", overallAccuracy: 0, activePatterns: 0, pendingPatterns: 0,
  learningQueue: 0, promotionQueue: 0, confidenceScore: 0, todayImprovements: 0, updatedAt: "",
};

export function useLearningSummary() {
  return useLearningPolling(getLearningSummary, 5000, DEFAULT);
}
