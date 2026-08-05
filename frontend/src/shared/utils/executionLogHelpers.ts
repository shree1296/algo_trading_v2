/**
 * ===============================================================
 * Execution Log Helpers — shared display utilities for BotLog & Latency
 * Layer 0 — Shared Infrastructure
 * ===============================================================
 *
 * Centralizes duplicate helper functions that were previously
 * defined identically in BotLog.tsx and Latency.tsx.
 *
 * ===============================================================
 */

import type { StageStatus, ExecutionLogItem } from "../../dashboard_v2/Hooks/useTradingCockpitStream";
import {
  COLOR_SUCCESS,
  COLOR_DANGER,
  COLOR_WARNING,
  COLOR_MUTED,
} from "../theme/colors";

/**
 * Map a stage status to its display color.
 */
export function statusColor(status: StageStatus): string {
  if (status === "PASS") return COLOR_SUCCESS;
  if (status === "FAIL") return COLOR_DANGER;
  if (status === "RUNNING") return COLOR_WARNING;
  return COLOR_MUTED;
}

/**
 * Map a latency value (ms) to a color threshold.
 */
export function latencyColor(latency?: number): string {
  if (latency == null) return COLOR_MUTED;
  if (latency < 30) return COLOR_SUCCESS;
  if (latency < 100) return COLOR_WARNING;
  return COLOR_DANGER;
}

/**
 * Format a latency value for display.
 */
export function formatLatency(latency?: number): string {
  return latency == null ? "--" : `${latency} ms`;
}

/**
 * Derive a human-readable component name from an execution log item.
 */
export function componentName(item: ExecutionLogItem): string {
  const text = `${item.stage} ${item.metric}`.toUpperCase();
  if (text.includes("SCANNER")) return "Scanner";
  if (text.includes("PROBABILITY")) return "Probability";
  if (text.includes("BRAIN")) return "Brain";
  if (text.includes("LIQUIDITY")) return "Liquidity";
  if (text.includes("RISK")) return "Risk";
  if (text.includes("ADAPTIVE")) return "Adaptive";
  if (text.includes("BROKER")) return "Broker ACK";
  if (text.includes("FILL") || text.includes("EXCHANGE")) return "Exchange Fill";
  if (text.includes("ORDER") || text.includes("EXECUTION")) return "Order Manager";
  if (text.includes("POSITION")) return "Position";
  if (text.includes("DECISION")) return "Decision";
  if (text.includes("DASHBOARD") || text.includes("UI") || text.includes("UPDATE")) return "Dashboard Update";
  if (text.includes("TOTAL") || text.includes("TOTAL_LATENCY")) return "TOTAL";
  return item.stage || "Engine";
}

