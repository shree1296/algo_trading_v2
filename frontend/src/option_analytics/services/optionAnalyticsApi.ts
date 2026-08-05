import axios from "axios";
import { API_BASE } from "../../config/api";
import type { ChainSummaryResponse } from "../types/analytics";
import type { OptionChainResponse } from "../types/option_chain";
import type { GreeksResponse } from "../types/greeks";
import type { IVSmileResponse } from "../types/iv";
import type { PCRMaxPainResponse } from "../types/pcr";
import type { OIAnalyticsResponse } from "../types/oi";
import type { IntradayAnalyticsResponse, OptionInsightsResponse } from "../types/analytics";

const api = axios.create({
  baseURL: API_BASE,
  timeout: 15000,
});

function params(instrument: string, expiry: string) {
  return { instrument, expiry };
}

export async function getChainSummary(instrument: string, expiry: string): Promise<ChainSummaryResponse> {
  const resp = await api.get("/api/v1/option-analytics/summary", { params: params(instrument, expiry) });
  return resp.data;
}

export async function getOptionChain(instrument: string, expiry: string): Promise<OptionChainResponse> {
  const resp = await api.get("/api/v1/option-analytics/chain", { params: params(instrument, expiry) });
  return resp.data;
}

export async function getGreeks(instrument: string, expiry: string): Promise<GreeksResponse> {
  const resp = await api.get("/api/v1/option-analytics/greeks", { params: params(instrument, expiry) });
  return resp.data;
}

export async function getIVSmile(instrument: string, expiry: string): Promise<IVSmileResponse> {
  const resp = await api.get("/api/v1/option-analytics/iv-smile", { params: params(instrument, expiry) });
  return resp.data;
}

export async function getPCRMaxPain(instrument: string, expiry: string): Promise<PCRMaxPainResponse> {
  const resp = await api.get("/api/v1/option-analytics/pcr-maxpain", { params: params(instrument, expiry) });
  return resp.data;
}

export async function getOIAnalytics(instrument: string, expiry: string): Promise<OIAnalyticsResponse> {
  const resp = await api.get("/api/v1/option-analytics/oi", { params: params(instrument, expiry) });
  return resp.data;
}

export async function getIntradayAnalytics(instrument: string, expiry: string): Promise<IntradayAnalyticsResponse> {
  const resp = await api.get("/api/v1/option-analytics/intraday", { params: params(instrument, expiry) });
  return resp.data;
}

export async function getOptionInsights(instrument: string, expiry: string): Promise<OptionInsightsResponse> {
  const resp = await api.get("/api/v1/option-analytics/insights", { params: params(instrument, expiry) });
  return resp.data;
}
