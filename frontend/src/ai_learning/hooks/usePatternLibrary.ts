import { useLearningPolling } from "./useLearningPolling";
import { getPatternLibrary } from "../services/learningApi";
import type { PatternLibraryResponse } from "../types/pattern_library";

const DEFAULT: PatternLibraryResponse = { patterns: [], totalCount: 0, page: 1, pageSize: 20, totalPages: 1, updatedAt: "" };

export function usePatternLibrary() {
  return useLearningPolling(() => getPatternLibrary(1, 20), 10000, DEFAULT);
}
