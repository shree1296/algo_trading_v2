import axios from "axios";
import { API_BASE } from "../../config/api";
import type { PortfolioSummaryResponse } from "../types/portfolio";
import type { OpenPositionsResponse } from "../types/position";
import type { ClosedTradesResponse } from "../types/trade";
import type { PnLAnalyticsResponse, PerformanceMetricsResponse } from "../types/performance";
import type { CapitalAllocationResponse } from "../types/capital";
import type { DrawdownResponse, PortfolioRiskResponse, EquityCurveResponse, PortfolioInsightsResponse } from "../types/risk";

const api = axios.create({
  baseURL: API_BASE,
  timeout: 15000,
});

export async function getPortfolioSummary(): Promise<PortfolioSummaryResponse> {
  const resp = await api.get("/api/v2/portfolio/summary");
  return resp.data;
}

export async function getOpenPositions(): Promise<OpenPositionsResponse> {
  const resp = await api.get("/api/v2/portfolio/open-positions");
  return resp.data;
}

export async function getClosedTrades(): Promise<ClosedTradesResponse> {
  const resp = await api.get("/api/v2/portfolio/closed-trades");
  return resp.data;
}

export async function getProfitLossAnalytics(): Promise<PnLAnalyticsResponse> {
  const resp = await api.get("/api/v2/portfolio/profit-loss");
  return resp.data;
}

export async function getCapitalAllocation(): Promise<CapitalAllocationResponse> {
  const resp = await api.get("/api/v2/portfolio/capital");
  return resp.data;
}

export async function getDrawdown(): Promise<DrawdownResponse> {
  const resp = await api.get("/api/v2/portfolio/drawdown");
  return resp.data;
}

export async function getPerformanceMetrics(): Promise<PerformanceMetricsResponse> {
  const resp = await api.get("/api/v2/portfolio/performance");
  return resp.data;
}

export async function getEquityCurve(timeframe?: string): Promise<EquityCurveResponse> {
  const resp = await api.get("/api/v2/portfolio/equity-curve", {
    params: timeframe ? { timeframe } : undefined,
  });
  return resp.data;
}

export async function getPortfolioRisk(): Promise<PortfolioRiskResponse> {
  const resp = await api.get("/api/v2/portfolio/risk");
  return resp.data;
}

export async function getPortfolioInsights(): Promise<PortfolioInsightsResponse> {
  const resp = await api.get("/api/v2/portfolio/insights");
  return resp.data;
}

