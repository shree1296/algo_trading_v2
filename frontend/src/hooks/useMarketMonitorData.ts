import { useEffect, useState } from 'react';
import axios from 'axios';
import { API_BASE } from '../config/api';
import { usePollingCache } from '../shared/providers/PollingCacheProvider';
import {
  useIndexStream,
  type IndexTickData,
  type IndexAnalyticsData,
  type IndexOptionChainData,
  type IndexStreamState,
} from './useIndexStream';

// ── VIX Data ──────────────────────────────────────────────────────────
export interface VixTickData {
  ltp: number;
  volume: number;
  oi: number;
  timestamp: number;
}

export interface VixSnapshot {
  spot: number;
  change: number;
  high: number;
  low: number;
  volume: number;
  timestamp: number;
}

// ── Health / Diagnostics ──────────────────────────────────────────────
export interface BackendHealth {
  status: string;
  version: string;
  uptime: number;
  layer1_status: string;
  layer2_status: string;
  market_open: boolean;
  connected_since: string | null;
}

export interface DiagnosticsData {
  backendVersion: string;
  webSocketState: 'CONNECTED' | 'DISCONNECTED' | 'RECONNECTING';
  connectedSince: string | null;
  tickRatePerSec: number;
  latencyMs: number | null;
  subscriptionCount: number;
  currentAtm: { nifty: number; banknifty: number };
  marketOpen: boolean;
  backendUptime: number;
  layer1Status: string;
  layer2Status: string;
  lastRefreshTime: string;
  backendReachable: boolean;
}

// ── Consolidated return type ──────────────────────────────────────────
export interface MarketMonitorData {
  // Indices
  nifty: IndexTickData | null;
  banknifty: IndexTickData | null;
  vix: VixSnapshot | null;

  // Analytics (PCR, Max Pain derived from option chains)
  analytics: {
    nifty: IndexAnalyticsData | null;
    banknifty: IndexAnalyticsData | null;
  };

  // Option Chains
  optionChains: {
    nifty: IndexOptionChainData | null;
    banknifty: IndexOptionChainData | null;
  };

  // Diagnostics
  diagnostics: DiagnosticsData;
}

// ── Polling intervals (single shared cache) ──────────────────────────
const VIX_POLL_MS = 2000;
const HEALTH_POLL_MS = 5000;

function nowISO(): string {
  return new Date().toISOString();
}

/** Shared-cache fetcher for VIX endpoint. */
async function fetchVix(): Promise<VixSnapshot> {
  const resp = await axios.get(`${API_BASE}/api/v1/market/vix`);
  const d = resp.data;
  return {
    spot: Number(d.spot ?? d.ltp ?? 0),
    change: Number(d.change ?? 0),
    high: Number(d.high ?? 0),
    low: Number(d.low ?? 0),
    volume: Number(d.volume ?? 0),
    timestamp: Number(d.timestamp ?? Date.now() / 1000),
  };
}

/** Shared-cache fetcher for health endpoint. */
async function fetchHealth(): Promise<BackendHealth> {
  const resp = await axios.get(`${API_BASE}/api/v1/system/health`);
  return resp.data as BackendHealth;
}

/**
 * Consolidated hook for the Market Monitor dashboard.
 *
 * Supplies:
 *  - NIFTY, BANKNIFTY spot data (via shared MarketStreamProvider)
 *  - INDIA VIX spot data (via shared PollingCache)
 *  - Analytics (PCR, Max Pain, sentiment)
 *  - Option chains
 *  - Full diagnostics (connection, latency, health, subscriptions)
 *
 * NOTE: No local timers. VIX/Health polling is delegated to the shared
 * PollingCacheProvider — ONE timer per endpoint, shared across all pages.
 * Index data is delegated to the single authoritative MarketStreamProvider.
 */
export function useMarketMonitorData(): MarketMonitorData {
  // Use the shared index stream (redirects to MarketStreamProvider — NO own WS/timer).
  const indexStream: IndexStreamState = useIndexStream();

  // ── VIX (shared polling cache) ─────────────────────────────────────
  const {
    data: vixData,
    error: _vixError,
    loading: _vixLoading,
  } = usePollingCache<VixSnapshot>('/api/v1/market/vix', fetchVix, VIX_POLL_MS);

  // ── Health (shared polling cache) ──────────────────────────────────
  const {
    data: healthData,
    error: _healthError,
    loading: _healthLoading,
  } = usePollingCache<BackendHealth>(
    '/api/v1/system/health',
    fetchHealth,
    HEALTH_POLL_MS,
  );

  // ── Diagnostics state ───────────────────────────────────────────────
  const [diagnostics, setDiagnostics] = useState<DiagnosticsData>({
    backendVersion: '-',
    webSocketState: 'DISCONNECTED',
    connectedSince: null,
    tickRatePerSec: 0,
    latencyMs: null,
    subscriptionCount: 0,
    currentAtm: { nifty: 0, banknifty: 0 },
    marketOpen: false,
    backendUptime: 0,
    layer1Status: 'UNKNOWN',
    layer2Status: 'UNKNOWN',
    lastRefreshTime: nowISO(),
    backendReachable: false,
  });

  // ── Update diagnostics from health cache ────────────────────────────
  useEffect(() => {
    if (!healthData) return;
    setDiagnostics((prev) => ({
      ...prev,
      backendVersion: String(healthData.version ?? healthData.status ?? '-'),
      backendUptime: Number(healthData.uptime ?? 0),
      marketOpen: Boolean(healthData.market_open ?? false),
      layer1Status: String(healthData.layer1_status ?? 'UNKNOWN'),
      layer2Status: String(healthData.layer2_status ?? 'UNKNOWN'),
      backendReachable: true,
      connectedSince: healthData.connected_since ?? prev.connectedSince,
      lastRefreshTime: nowISO(),
    }));
  }, [healthData]);

  // ── Update diagnostics from index stream state ──────────────────────
  useEffect(() => {
    setDiagnostics((prev) => ({
      ...prev,
      webSocketState: indexStream.connected ? 'CONNECTED' : 'DISCONNECTED',
      latencyMs: indexStream.latencyMs,
      tickRatePerSec: indexStream.nifty || indexStream.banknifty ? 1 : 0,
      currentAtm: {
        nifty: indexStream.niftyOptionChain?.atm ?? prev.currentAtm.nifty,
        banknifty: indexStream.bankniftyOptionChain?.atm ?? prev.currentAtm.banknifty,
      },
      lastRefreshTime: nowISO(),
    }));
  }, [
    indexStream.connected,
    indexStream.latencyMs,
    indexStream.niftyOptionChain?.atm,
    indexStream.bankniftyOptionChain?.atm,
    indexStream.nifty,
    indexStream.banknifty,
  ]);

  // ── Build consolidated return ───────────────────────────────────────
  return {
    nifty: indexStream.nifty,
    banknifty: indexStream.banknifty,
    vix: vixData,
    analytics: {
      nifty: indexStream.niftyAnalytics,
      banknifty: indexStream.bankniftyAnalytics,
    },
    optionChains: {
      nifty: indexStream.niftyOptionChain,
      banknifty: indexStream.bankniftyOptionChain,
    },
    diagnostics,
  };
}

