import axios from "axios";
import { API_BASE } from "../../config/api";
import type {
  MarketSummary,
  MarketBreadth,
  MarketRegime,
  SectorRotationItem,
  MoneyFlow,
  RelativeStrengthItem,
  IndustryRankingItem,
  HeatmapItem,
  MarketLeaders,
  MarketCommentary,
} from "../types/market";

const api = axios.create({
  baseURL: API_BASE,
  timeout: 15000,
});

// ── Market Summary (KPI Strip) ─────────────────────────────────

export async function getMarketSummary(): Promise<MarketSummary> {
  const resp = await api.get<MarketSummary>("/api/v1/market/summary");
  return resp.data;
}

// ── Market Breadth ─────────────────────────────────────────────

export async function getMarketBreadth(): Promise<MarketBreadth> {
  const resp = await api.get<MarketBreadth>("/api/v1/market/breadth");
  return resp.data;
}

// ── Market Regime ──────────────────────────────────────────────

export async function getMarketRegime(): Promise<MarketRegime> {
  const resp = await api.get<MarketRegime>("/api/v1/market/regime");
  return resp.data;
}

// ── Sector Rotation ────────────────────────────────────────────

export async function getSectorRotation(): Promise<SectorRotationItem[]> {
  const resp = await api.get<SectorRotationItem[]>("/api/v1/market/sector-rotation");
  return resp.data;
}

// ── Money Flow ─────────────────────────────────────────────────

export async function getMoneyFlow(): Promise<MoneyFlow> {
  const resp = await api.get<MoneyFlow>("/api/v1/market/money-flow");
  return resp.data;
}

// ── Relative Strength ──────────────────────────────────────────

export async function getRelativeStrength(): Promise<RelativeStrengthItem[]> {
  const resp = await api.get<RelativeStrengthItem[]>("/api/v1/market/relative-strength");
  return resp.data;
}

// ── Industry Ranking ───────────────────────────────────────────

export async function getIndustryRanking(): Promise<IndustryRankingItem[]> {
  const resp = await api.get<IndustryRankingItem[]>("/api/v1/market/industry-ranking");
  return resp.data;
}

// ── Market Heatmap ─────────────────────────────────────────────

export async function getMarketHeatmap(): Promise<HeatmapItem[]> {
  const resp = await api.get<HeatmapItem[]>("/api/v1/market/heatmap");
  return resp.data;
}

// ── Market Leaders (New Highs / New Lows) ──────────────────────

export async function getMarketLeaders(): Promise<MarketLeaders> {
  const resp = await api.get<MarketLeaders>("/api/v1/market/leaders");
  return resp.data;
}

// ── Market Commentary ──────────────────────────────────────────

export async function getMarketCommentary(): Promise<MarketCommentary> {
  const resp = await api.get<MarketCommentary>("/api/v1/market/commentary");
  return resp.data;
}
