import { useLearningPolling } from "./useLearningPolling";
import { getPromotionQueue } from "../services/learningApi";

const DEFAULT = { queue: [], totalCount: 0, updatedAt: "" };

export function usePromotionQueue() {
  return useLearningPolling(getPromotionQueue, 5000, DEFAULT);
}
