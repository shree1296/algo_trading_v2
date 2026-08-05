import { useLearningPolling } from "./useLearningPolling";
import { getPatternDiscovery } from "../services/learningApi";
import type { PatternDiscoveryResponse } from "../types/pattern";

const DEFAULT: PatternDiscoveryResponse = { patterns: [], totalCount: 0, updatedAt: "" };

export function usePatternDiscovery() {
  return useLearningPolling(getPatternDiscovery, 5000, DEFAULT);
}
