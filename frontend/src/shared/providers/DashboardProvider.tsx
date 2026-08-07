/**
 * ================================================================
 * DashboardProvider — Composes shared providers
 * Layer 0 — Shared Infrastructure
 * ================================================================
 *
 * Wraps the entire application with:
 *   1. MarketStreamProvider — single source of truth for market data
 *
 * Every page reads from this provider. No widget creates its own
 * data pipeline.
 *
 * Polling is handled by the shared `usePolling` hook (module-level cache),
 * so no separate polling-cache provider is required.
 *
 * ================================================================
 */

import { type ReactNode } from "react";
import { useDashboardRefreshManager } from "../hooks/useDashboardRefreshManager";
import { MarketStreamProvider } from "./MarketStreamProvider";

interface DashboardProviderProps {
  children: ReactNode;
}

/**
 * Root provider for the entire dashboard.
 * Wrap this around <Router> in App.tsx.
 */
export function DashboardProvider({ children }: DashboardProviderProps) {
  useDashboardRefreshManager();

  return <MarketStreamProvider>{children}</MarketStreamProvider>;
}
