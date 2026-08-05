export interface PatternLibraryItem {
  patternName: string;
  category: string;
  marketRegime: string;
  occurrences: number;
  accuracy: number;
  confidence: number;
  profitFactor: number;
  version: string;
  status: string;
  createdAt: string;
  updatedAt: string;
}

export interface PatternLibraryResponse {
  patterns: PatternLibraryItem[];
  totalCount: number;
  page: number;
  pageSize: number;
  totalPages: number;
  updatedAt: string;
}
