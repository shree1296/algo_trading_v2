import { useLearningPolling } from "./useLearningPolling";
import { getPatternLibrary } from "../services/learningApi";
import type { PatternLibraryResponse } from "../types/pattern_library";

const DEFAULT: PatternLibraryResponse = { patterns: [], totalCount: 0, page: 1, pageSize: 20, totalPages: 1, updatedAt: "" };

// Stable module-level fetcher — its identity never changes across renders,
// so the polling effect is not torn down and re-created (root cause of flashing).
const fetchFirstPage = () => getPatternLibrary(1, 20);

export function usePatternLibrary() {
  return useLearningPolling(fetchFirstPage, 10000, DEFAULT);
}
