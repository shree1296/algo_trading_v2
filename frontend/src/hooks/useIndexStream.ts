import {
  useMarketStreamTick,
  useMarketStreamAnalytics,
  useMarketStreamOptionChain,
  useMarketStreamConnection,
} from '../shared/hooks/useMarketStream';

export interface IndexTickData {
  ltp: number;
  volume: number;
  oi: number;
  timestamp: number;
}

export interface IndexSnapshot {
  NIFTY: IndexTickData | null;
  BANKNIFTY: IndexTickData | null;
}

export interface IndexAnalyticsData {
  pcr: number | null;
  max_pain: number | null;
  sentiment: string;
  regime: string;
  chain_quality: Record<string, any>;
  atm: number;
  spot: number;
  expiry: string | null;
}

export interface IndexOptionChainEntry {
  strike: number;
  expiry: string;
  ce_ltp: number;
  ce_oi: number;
  ce_volume: number;
  pe_ltp: number;
  pe_oi: number;
  pe_volume: number;
  [key: string]: any;
}

export interface IndexOptionChainData {
  atm: number;
  spot: number;
  pcr: number | null;
  max_pain: number | null;
  expiry: string | null;
  chain: IndexOptionChainEntry[];
}

export interface IndexStreamState {
  connected: boolean;
  latencyMs: number | null;
  nifty: IndexTickData | null;
  banknifty: IndexTickData | null;
  niftyAnalytics: IndexAnalyticsData | null;
  bankniftyAnalytics: IndexAnalyticsData | null;
  niftyOptionChain: IndexOptionChainData | null;
  bankniftyOptionChain: IndexOptionChainData | null;
}

/**
 * @deprecated
 * Use `useMarketStream` / `useMarketStreamTick` / `useMarketStreamAnalytics`
 * from `shared/hooks/useMarketStream` instead.
 *
 * This hook is kept for backward compatibility and internally redirects to the
 * shared MarketStreamProvider. It does NOT open its own WebSocket and does NOT
 * create its own polling timer. All market data flows through the single
 * authoritative MarketStreamProvider.
 *
 * Deprecated: connect to the shared provider rather than creating a duplicate
 * WebSocket connection to /api/v1/ws/index-stream.
 */

// ── Conversion helpers: shared MarketTick → IndexTickData ────────────
function toIndexTick(value: { ltp?: number; volume?: number; oi?: number; timestamp?: number } | null): IndexTickData | null {
  if (!value || value.ltp == null) return null;
  return {
    ltp: Number(value.ltp),
    volume: Number(value.volume ?? 0),
    oi: Number(value.oi ?? 0),
    timestamp: Number(value.timestamp ?? Date.now() / 1000),
  };
}

// ── Conversion helpers: shared MarketAnalytics → IndexAnalyticsData ──
function toIndexAnalytics(value: {
  pcr?: number | null;
  maxPain?: number | null;
  sentiment?: string;
  regime?: string;
  chainQuality?: Record<string, unknown>;
  atm?: number;
  spot?: number;
  expiry?: string | null;
} | null): IndexAnalyticsData | null {
  if (!value) return null;
  return {
    pcr: value.pcr ?? null,
    max_pain: value.maxPain ?? null,
    sentiment: String(value.sentiment ?? 'NEUTRAL'),
    regime: String(value.regime ?? 'STABLE'),
    chain_quality: (value.chainQuality as Record<string, any>) ?? {},
    atm: Number(value.atm ?? 0),
    spot: Number(value.spot ?? 0),
    expiry: value.expiry ?? null,
  };
}

// ── Conversion helpers: shared OptionChainSnapshot → IndexOptionChainData
function toIndexOptionChain(value: {
  atm?: number;
  spot?: number;
  pcr?: number | null;
  maxPain?: number | null;
  expiry?: string | null;
  chain?: unknown[];
} | null): IndexOptionChainData | null {
  if (!value) return null;
  return {
    atm: Number(value.atm ?? 0),
    spot: Number(value.spot ?? 0),
    pcr: value.pcr ?? null,
    max_pain: value.maxPain ?? null,
    expiry: value.expiry ?? null,
    chain: (value.chain as IndexOptionChainEntry[]) ?? [],
  };
}

/**
 * Backward-compatible hook that reads from the shared MarketStreamProvider.
 *
 * NOTE: This hook no longer opens its own WebSocket or polling timer.
 * It reads the single authoritative market stream from the provider.
 */
export function useIndexStream(): IndexStreamState {
  // Consume from the shared MarketStreamProvider (single source of truth).
  const niftyTick = useMarketStreamTick('NIFTY');
  const bankniftyTick = useMarketStreamTick('BANKNIFTY');
  const niftyAnalytics = useMarketStreamAnalytics('NIFTY');
  const bankniftyAnalytics = useMarketStreamAnalytics('BANKNIFTY');
  const niftyOptionChain = useMarketStreamOptionChain('NIFTY');
  const bankniftyOptionChain = useMarketStreamOptionChain('BANKNIFTY');
  const connection = useMarketStreamConnection();

  return {
    connected: connection.isConnected,
    latencyMs: connection.latencyMs,
    nifty: toIndexTick(niftyTick),
    banknifty: toIndexTick(bankniftyTick),
    niftyAnalytics: toIndexAnalytics(niftyAnalytics),
    bankniftyAnalytics: toIndexAnalytics(bankniftyAnalytics),
    niftyOptionChain: toIndexOptionChain(niftyOptionChain),
    bankniftyOptionChain: toIndexOptionChain(bankniftyOptionChain),
  };
}
