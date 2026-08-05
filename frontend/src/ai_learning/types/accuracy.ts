export interface ModelAccuracyResponse {
  overallAccuracy: number;
  accuracy7Day: number;
  accuracy30Day: number;
  bullAccuracy: number;
  bearAccuracy: number;
  neutralAccuracy: number;
  predictionAccuracy: number;
  executionAccuracy: number;
  accuracyTrend: { date: string; accuracy: number }[];
  rollingAccuracy: { window: string; accuracy: number }[];
  versionComparison: { version: string; accuracy: number }[];
  updatedAt: string;
}
