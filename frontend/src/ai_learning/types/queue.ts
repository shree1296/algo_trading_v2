export interface LearningQueueItem {
  pattern: string;
  currentConfidence: number;
  requiredSamples: number;
  collectedSamples: number;
  learningProgress: number;
  estimatedCompletion: string;
  currentStatus: string;
}

export interface PromotionQueueItem {
  pattern: string;
  accuracy: number;
  confidence: number;
  winRate: number;
  profitFactor: number;
  risk: number;
  promotionStatus: string;
  approvalStatus: string;
}
