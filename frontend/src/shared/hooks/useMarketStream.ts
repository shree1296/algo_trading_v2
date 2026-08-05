/**
 * ===============================================================
 * useMarketStream — Consume market data from MarketStreamProvider
 * Layer 0 — Shared Infrastructure
 * ===============================================================
 *
 * Primary hook for all widgets to access market data.
 * Never call API/WebSocket directly — always use this hook.
 *
 * Usage:
 *   const { ticks, analytics, health } = useMarketStream();
 *   const niftyTick = useMarketStreamTick("NIFTY");
 *   const niftyAnalytics = useMarketStreamAnalytics("NIFTY");
 *
 * ===============================================================
 */

import { useContext, useMemo } from "react";
import { MarketStreamContext, type MarketStreamContextValue } from "../providers/MarketStreamProvider";
import type { MarketTick, MarketAnalytics, OptionChainSnapshot } from "../types/feed";

/**
 * Full market stream context — use sparingly (for dashboard-level components).
 */
export function useMarketStream(): MarketStreamContextValue {
  const ctx = useContext(MarketStreamContext);
  if (!ctx) {
    throw new Error(
      "useMarketStream must be used within a <MarketStreamProvider>",
    );
  }
  return ctx;
}

/**
 * Latest tick for a specific instrument.
 */
export function useMarketStreamTick(instrumentId: string): MarketTick | null {
  const { ticks } = useMarketStream();
  return useMemo(() => ticks[instrumentId] ?? null, [ticks, instrumentId]);
}

/**
 * Latest analytics for a specific instrument.
 */
export function useMarketStreamAnalytics(instrumentId: string): MarketAnalytics | null {
  const { analytics } = useMarketStream();
  return useMemo(() => analytics[instrumentId] ?? null, [analytics, instrumentId]);
}

/**
 * Latest option chain for a specific instrument.
 */
export function useMarketStreamOptionChain(instrumentId: string): OptionChainSnapshot | null {
  const { optionChains } = useMarketStream();
  return useMemo(() => optionChains[instrumentId] ?? null, [optionChains, instrumentId]);
}

/**
 * Connection state of the market stream.
 */
export function useMarketStreamConnection() {
  const { health } = useMarketStream();
  return useMemo(
    () => ({
      connectionState: health.connectionState,
      isConnected: health.connectionState === "connected",
      latencyMs: health.latencyMs,
      ticksReceived: health.ticksReceived,
      lastTickAt: health.lastTickAt,
      lastHeartbeatAt: health.lastHeartbeatAt,
    }),
    [health],
  );
}

/**
 * Data age for a specific instrument (ms since last tick).
 */
export function useMarketStreamAge(instrumentId: string): number {
  const { lastTickAt, age } = useMarketStream();
  const lastTick = lastTickAt[instrumentId];
  if (lastTick == null) return 0;
  return useMemo(() => {
    // We use the global 'age' as a proxy since it's already updated every 1s
    return age;
  }, [age]);
}
