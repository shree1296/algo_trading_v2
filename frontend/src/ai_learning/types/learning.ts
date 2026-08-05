export interface LearningSummaryResponse {
  modelVersion: string;
  overallAccuracy: number;
  activePatterns: number;
  pendingPatterns: number;
  learningQueue: number;
  promotionQueue: number;
  confidenceScore: number;
  todayImprovements: number;
  updatedAt: string;
}

export interface IntradayAnalyticsResponse {
  instrument: string;
  expiry: string;
  oiTimeline: { time: string; value: number }[];
  pcrTimeline: { time: string; value: number }[];
  maxPainTimeline: { time: string; value: number }[];
  ivTimeline: { time: string; value: number }[];
  volumeTimeline: { time: string; value: number }[];
  greeksTimeline: { time: string; delta: number; gamma: number; theta: number; vega: number }[];
  updatedAt: string;
}

export interface LearningInsightsResponse {
  modelVersion: string;
  todayLearning: string;
  currentRecommendation: string;
  summary: string;
  confidence: number;
  factors: string[];
  updatedAt: string;
}
