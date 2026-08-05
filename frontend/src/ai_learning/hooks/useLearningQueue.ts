import { useLearningPolling } from "./useLearningPolling";
import { getLearningQueue } from "../services/learningApi";

const DEFAULT = { queue: [], totalCount: 0, updatedAt: "" };

export function useLearningQueue() {
  return useLearningPolling(getLearningQueue, 5000, DEFAULT);
}
