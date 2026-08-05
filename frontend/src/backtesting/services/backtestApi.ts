import axios from "axios";
import { API_BASE } from "../../config/api";
import type { BacktestStrategiesResponse } from "../types/strategy";
import type { BacktestConfigurationResponse, BacktestRunResponse, BacktestRunRequest, ExecutionStatusResponse, BacktestSummaryResponse, BacktestHistoryResponse, BacktestRunDetails } from "../types/backtest";
import type { BacktestTradesResponse } from "../types/trade";
import type { BacktestMetricsResponse, EquityCurveResponse } from "../types/metrics";
import type { BacktestRiskResponse, BacktestInsightsResponse } from "../types/risk";

const api = axios.create({ baseURL: API_BASE, timeout: 30000 });

export async function getBacktestStrategies(): Promise<BacktestStrategiesResponse> {
  const resp = await api.get("/api/v2/backtest/strategies");
  return resp.data;
}

export async function getBacktestConfiguration(): Promise<BacktestConfigurationResponse> {
  const resp = await api.get("/api/v2/backtest/configuration");
  return resp.data;
}

export async function runBacktest(req: BacktestRunRequest): Promise<BacktestRunResponse> {
  const resp = await api.post("/api/v2/backtest/run", req);
  return resp.data;
}

export async function getBacktestStatus(runId: string): Promise<ExecutionStatusResponse> {
  const resp = await api.get(`/api/v2/backtest/${runId}/status`);
  return resp.data;
}

export async function getBacktestSummary(runId: string): Promise<BacktestSummaryResponse> {
  const resp = await api.get(`/api/v2/backtest/${runId}/summary`);
  return resp.data;
}

export async function getBacktestTrades(runId: string): Promise<BacktestTradesResponse> {
  const resp = await api.get(`/api/v2/backtest/${runId}/trades`);
  return resp.data;
}

export async function getEquityCurve(runId: string): Promise<EquityCurveResponse> {
  const resp = await api.get(`/api/v2/backtest/${runId}/equity`);
  return resp.data;
}

export async function getBacktestMetrics(runId: string): Promise<BacktestMetricsResponse> {
  const resp = await api.get(`/api/v2/backtest/${runId}/metrics`);
  return resp.data;
}

export async function getBacktestRisk(runId: string): Promise<BacktestRiskResponse> {
  const resp = await api.get(`/api/v2/backtest/${runId}/risk`);
  return resp.data;
}

export async function getBacktestInsights(runId: string): Promise<BacktestInsightsResponse> {
  const resp = await api.get(`/api/v2/backtest/${runId}/insights`);
  return resp.data;
}

export async function getBacktestHistory(): Promise<BacktestHistoryResponse> {
  const resp = await api.get("/api/v2/backtest/history");
  return resp.data;
}

export async function getBacktestRun(runId: string): Promise<BacktestRunDetails> {
  const resp = await api.get(`/api/v2/backtest/${runId}`);
  return resp.data;
}

