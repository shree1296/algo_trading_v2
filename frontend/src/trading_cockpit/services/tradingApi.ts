/**
 * ===============================================================
 * Trading Cockpit API — consolidated HTTP service
 * ===============================================================
 *
 * Centralizes all API calls for the Trading Cockpit page.
 * Re-exports dashboard_v2 APIs for convenience.
 *
 * No business logic here — only API fetch functions.
 * ===============================================================
 */

import axios from 'axios';
import { API_BASE } from '../../config/api';
import type { AIReasoning } from '../types/decision';
import type { SystemHealth } from '../types/health';

const api = axios.create({
  baseURL: API_BASE,
  timeout: 10000,
});

// ── Re-exports from dashboard_v2 ───────────────────────────────
// These are centralized here so Trading Cockpit components import
// from one place instead of two.

export { getDashboardHeader } from '../../dashboard_v2/Services/dashboardApi';
export { getCurrentDecision } from '../../dashboard_v2/Services/dashboardApi';
export { getDashboardAnalytics } from '../../dashboard_v2/Services/dashboardApi';
export { getDashboardBrokerStatus } from '../../dashboard_v2/Services/dashboardApi';
export { getDashboardPortfolio } from '../../dashboard_v2/Services/dashboardApi';

// ── AI Reasoning ───────────────────────────────────────────────

export async function getAIReasoning(): Promise<AIReasoning> {
  // Source of truth: GET /api/v1/ai/reasoning → ExplainabilityEngine
  // (Layer 16). No mock data — backend is the single source of truth.
  const resp = await api.get("/api/v1/ai/reasoning");
  return resp.data;
}

// ── Monitoring Health Response (from /api/v1/monitoring/health) ──

export interface MonitoringHealthResponse {
  feed: { status: string; color: string };
  broker: { status: string; color: string };
  runtime: { status: string; color: string };
  learning?: { status: string; color?: string };
  eventBus: { status: string; color: string };
  cpu: { value: string; status: string; color: string };
  memory: { value: string; status: string; color: string };
  /** Overall aggregate health */
  overall: { status: string; color: string; score: number };
  /** Database health (may be from metrics endpoint) */
  database?: { status: string; connections?: number; responseTimeMs?: number | null };
  /** Latency health (may be from latency endpoint) */
  latency?: { status: string; color?: string };
}

// ── System Health ──────────────────────────────────────────────

export async function getSystemHealth(): Promise<MonitoringHealthResponse> {
  // Source of truth: GET /api/v1/monitoring/health
  // Backend MonitoringManager exposes 11 endpoints — we use the
  // aggregate /health endpoint as the single source for the ribbon.
  const resp = await api.get("/api/v1/monitoring/health");
  return resp.data;
}
