export interface FeatureImportanceItem {
  feature: string;
  importance: number;
  contribution: number;
  direction: string;
  stability: number;
  trend: string;
}

export interface FeatureImportanceResponse {
  features: FeatureImportanceItem[];
  totalCount: number;
  updatedAt: string;
}
