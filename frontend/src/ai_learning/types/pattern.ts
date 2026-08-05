export interface DiscoveredPattern {
  patternName: string;
  discoveryTime: string;
  occurrences: number;
  confidence: number;
  marketRegime: string;
  instrument: string;
  strategy: string;
  currentStatus: string;
}

export interface PatternDiscoveryResponse {
  patterns: DiscoveredPattern[];
  totalCount: number;
  updatedAt: string;
}
