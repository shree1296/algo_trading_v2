import axios from "axios";
import { API_BASE } from "../../config/api";
import type { RuntimeHealthResponse } from "../types/runtime";
import type { WebSocketStatusResponse } from "../types/websocket";
import type { BrokerMonitoringResponse } from "../types/broker";
import type { SchedulerResponse } from "../types/scheduler";
import type { SystemMetricsResponse } from "../types/metrics";
import type { LogsResponse } from "../types/logs";
import type { LatencyMetricsResponse } from "../types/latency";
import type { AlertsResponse } from "../types/alerts";

const api = axios.create({ baseURL: API_BASE, timeout: 15000 });

export interface PlatformHealthResponse {
  status: string;
  timestamp: string;
  overall: { status: string; color: string; score: number };
  runtime: { status: string; color: string };
  broker: { status: string; color: string };
  feed: { status: string; color: string };
  scheduler: { status: string; color: string };
  eventBus: { status: string; color: string };
  cpu: { value: string; status: string; color: string };
  memory: { value: string; status: string; color: string };
  uptime: { value: string; status: string; color: string };
  errorCount: number;
}

export interface DebugEndpointsResponse {
  status: string;
  timestamp: string;
  endpoints: { name: string; endpoint: string; status: string; responseTimeMs: number | null; lastUpdated?: string }[];
}

export async function getPlatformHealth(): Promise<PlatformHealthResponse> {
  const resp = await api.get("/api/v1/monitoring/health");
  return resp.data;
}

export async function getRuntimeHealth(): Promise<RuntimeHealthResponse> {
  const resp = await api.get("/api/v1/monitoring/projection");
  return resp.data.runtime;
}

export async function getWebSocketStatus(): Promise<WebSocketStatusResponse> {
  const resp = await api.get("/api/v1/monitoring/projection");
  return resp.data.websocket;
}

export async function getEventBus(): Promise<{
  status: string;
  timestamp: string;
  publishedEvents: number;
  consumedEvents: number;
  queueDepth: number;
  averageDelayMs: number | null;
  droppedEvents: number;
  slowConsumers: number;
  fastestConsumer: string;
  lastEvent: string | null;
  lastEventTimestamp: string | null;
  registeredEvents: string[];
  subscriberCount: number;
  queueHealthy: boolean;
}> {
  const resp = await api.get("/api/v1/monitoring/projection");
  return resp.data.eventBus;
}

export async function getScheduler(): Promise<SchedulerResponse> {
  const resp = await api.get("/api/v1/monitoring/projection");
  return resp.data.scheduler;
}

export async function getBrokerMonitoring(): Promise<BrokerMonitoringResponse> {
  const resp = await api.get("/api/v1/monitoring/broker");
  return resp.data;
}

export async function getSystemMetrics(): Promise<SystemMetricsResponse> {
  const resp = await api.get("/api/v1/monitoring/metrics");
  return resp.data;
}

export async function getLogs(params?: {
  level?: string;
  component?: string;
  search?: string;
  time_from?: string;
  time_to?: string;
  limit?: number;
}): Promise<LogsResponse> {
  const resp = await api.get("/api/v1/monitoring/logs", { params });
  return resp.data;
}

export async function getDebugEndpoints(): Promise<DebugEndpointsResponse> {
  const resp = await api.get("/api/v1/monitoring/debug");
  return resp.data;
}

export async function getLatencyMetrics(): Promise<LatencyMetricsResponse> {
  const resp = await api.get("/api/v1/monitoring/latency");
  return resp.data;
}

export async function getSystemAlerts(): Promise<AlertsResponse> {
  const resp = await api.get("/api/v1/monitoring/alerts");
  return resp.data;
}
