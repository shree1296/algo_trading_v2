import axios from "axios";
import { API_BASE } from "../../config/api";
import type { LearningSummaryResponse, LearningInsightsResponse } from "../types/learning";
import type { PatternDiscoveryResponse } from "../types/pattern";
import type { ConfidenceCalibrationResponse } from "../types/calibration";
import type { FeatureImportanceResponse } from "../types/feature";
import type { ModelAccuracyResponse } from "../types/accuracy";
import type { PatternLibraryResponse } from "../types/pattern_library";

const api = axios.create({
  baseURL: API_BASE,
  timeout: 15000,
});

export async function getLearningSummary(): Promise<LearningSummaryResponse> {
  const resp = await api.get("/api/v2/learning/summary");
  return resp.data;
}

export async function getPatternDiscovery(): Promise<PatternDiscoveryResponse> {
  const resp = await api.get("/api/v2/learning/pattern-discovery");
  return resp.data;
}

export async function getLearningQueue(): Promise<{ queue: { pattern: string; currentConfidence: number; requiredSamples: number; collectedSamples: number; learningProgress: number; estimatedCompletion: string; currentStatus: string }[]; totalCount: number; updatedAt: string }> {
  const resp = await api.get("/api/v2/learning/learning-queue");
  return resp.data;
}

export async function getPromotionQueue(): Promise<{ queue: { pattern: string; accuracy: number; confidence: number; winRate: number; profitFactor: number; risk: number; promotionStatus: string; approvalStatus: string }[]; totalCount: number; updatedAt: string }> {
  const resp = await api.get("/api/v2/learning/promotion-queue");
  return resp.data;
}

export async function getModelAccuracy(): Promise<ModelAccuracyResponse> {
  const resp = await api.get("/api/v2/learning/model-accuracy");
  return resp.data;
}

export async function getConfidenceCalibration(): Promise<ConfidenceCalibrationResponse> {
  const resp = await api.get("/api/v2/learning/confidence-calibration");
  return resp.data;
}

export async function getFeatureImportance(): Promise<FeatureImportanceResponse> {
  const resp = await api.get("/api/v2/learning/feature-importance");
  return resp.data;
}

export async function getPatternLibrary(page = 1, pageSize = 20): Promise<PatternLibraryResponse> {
  const resp = await api.get("/api/v2/learning/pattern-library", { params: { page, pageSize } });
  return resp.data;
}

export async function getLearningInsights(): Promise<LearningInsightsResponse> {
  const resp = await api.get("/api/v2/learning/insights");
  return resp.data;
}

export async function getLearningTimeline(): Promise<{ events: { time: string; type: string; description: string }[]; totalCount: number; updatedAt: string }> {
  const resp = await api.get("/api/v2/learning/timeline");
  return resp.data;
}
