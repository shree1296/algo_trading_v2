/**
 * ================================================================
 * DashboardProvider — Composes all shared providers
 * Layer 0 — Shared Infrastructure
 * ================================================================
 *
 * Wraps the entire application with:
 *   1. PollingCacheProvider — shared polling cache (one timer per endpoint)
 *   2. MarketStreamProvider — single source of truth for market data
 *   3. TradingCockpitProvider — scanner/execution/events
 *
 * Every page reads from these providers. No widget creates its own
 * data pipeline.
 *
 * Provider Ownership:
 *   - PollingCacheProvider owns: REST polling cache (VIX, health, learning, etc.)
 *   - MarketStreamProvider owns: index data, market summary, option chain, analytics
 *   - TradingCockpitProvider owns: scanner events, AI decisions, execution, orders
 *
 * ================================================================
 */

import { type ReactNode } from "react";
import { useDashboardRefreshManager } from "../../dashboard_v2/Hooks/useDashboardRefreshManager";
import { TradingCockpitProvider } from "../../dashboard_v2/Hooks/useTradingCockpitStream";
import { MarketStreamProvider } from "./MarketStreamProvider";
import { PollingCacheProvider } from "./PollingCacheProvider";

interface DashboardProviderProps {
  children: ReactNode;
}

/**
 * Root provider for the entire dashboard.
 * Wrap this around <Router> in App.tsx.
 *
 * Order matters:
 *   PollingCacheProvider (outermost — no deps)
 *   MarketStreamProvider (inner — may use polling)
 *   TradingCockpitProvider (innermost — may use market + polling)
 */
export function DashboardProvider({ children }: DashboardProviderProps) {
  useDashboardRefreshManager();

  return (
    <PollingCacheProvider>
      <MarketStreamProvider>
        <TradingCockpitProvider>
          {children}
        </TradingCockpitProvider>
      </MarketStreamProvider>
    </PollingCacheProvider>
  );
}

