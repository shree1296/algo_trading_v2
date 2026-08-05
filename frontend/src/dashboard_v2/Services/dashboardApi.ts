/**
 * ===============================================================
 * Dashboard API — consolidated HTTP service for dashboard_v2
 * ===============================================================
 *
 * Single axios instance, single source of endpoint paths.
 *
 * Hooks call these functions; they never know URL paths.
 *
 * Types live in ../Types/ (Dashboard.ts, Portfolio.ts, Broker.ts,
 * Analytics.ts, currentDecision.ts).
 * ===============================================================
 */

import axios from "axios";
import { API_BASE } from "../../config/api";

import type { MarketStatusPayload } from "../Types/Market";
import type { CurrentDecisionPayload } from "../Types/currentDecision";
import type { AnalyticsPayload } from "../Types/analytics";
import type { PortfolioResponse } from "../Types/portfolio";

const api = axios.create({
  baseURL: API_BASE,
  timeout: 10000,
});

// ── Dashboard Header ───────────────────────────────────────────

export async function getDashboardHeader(): Promise<MarketStatusPayload> {
  const resp = await api.get("/api/v1/dashboard/header");
  return resp.data;
}

// ── Dashboard Market ───────────────────────────────────────────
// Add getDashboardMarket() here when the frontend consumes it.

// ── Current Decision ───────────────────────────────────────────

export async function getCurrentDecision(): Promise<CurrentDecisionPayload> {
  const resp = await api.get("/api/v1/scanner/current-decision");
  return resp.data;
}

// ── Analytics ──────────────────────────────────────────────────

export async function getDashboardAnalytics(): Promise<AnalyticsPayload> {
  const resp = await api.get("/api/v1/dashboard/analytics");
  return resp.data;
}

// ── Broker ─────────────────────────────────────────────────────

export interface DashboardBrokerConnectionStatus {
  broker: {
    connected: boolean;
    status: string;
    provider: string;
  };
  session: {
    valid: boolean;
    expires_at?: string;
    remaining_seconds?: number;
  };
  funds: {
    available: number | null;
    used: number | null;
    total: number | null;
  };
  positions: {
    open_count: number;
    items: Array<{
      symbol: string;
      quantity: number;
      entry_price: number;
      average_price: number;
      pnl: number;
      product: string;
    }>;
  };
  orders: {
    today_count: number;
    pending_count: number;
    rejected_count: number;
    total_count?: number;
    sell_count?: number;
    execution_health?: number | null;
    items: {
      today: Array<{
        order_id: string;
        symbol: string;
        status: string;
        quantity: number;
      }>;
      pending: Array<{
        order_id: string;
        symbol: string;
        status: string;
        quantity: number;
      }>;
      rejected: Array<{
        order_id: string;
        symbol: string;
        status: string;
        rejection_reason: string;
      }>;
    };
  };
  performance: {
    average_fill_time_ms: number | null;
    last_api_latency_ms: number | null;
    last_api_time: string | null;
  };
  errors: {
    last_error: string | null;
    last_error_time: string | null;
  };
  protection?: {
    circuit_breaker: Record<string, unknown>;
    rate_limiter: Record<string, unknown>;
  };
  timestamp: string;
}

export async function getDashboardBrokerStatus(): Promise<DashboardBrokerConnectionStatus> {
  const resp = await api.get<DashboardBrokerConnectionStatus>(
    "/api/v1/broker/connection-status"
  );
  return resp.data;
}

// ── Portfolio ──────────────────────────────────────────────────

export async function getDashboardPortfolio(): Promise<PortfolioResponse> {
  const resp = await api.get<PortfolioResponse>("/api/v2/portfolio");
  return resp.data;
}

