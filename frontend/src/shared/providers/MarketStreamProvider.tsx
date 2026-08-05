/**
 * ===============================================================
 * MarketStreamProvider — Single Source of Truth for ALL Market Data
 * Layer 0 — Shared Infrastructure
 * ===============================================================
 *
 * Architecture:
 *
 *   MarketStreamProvider
 *   ├── WebSocket connection (index-stream + bot-log)
 *   ├── HTTP polling fallback
 *   ├── Instrument registry
 *   ├── Connection state tracker
 *   └── Exposes via React Context:
 *       ├── MarketTick[] (all instruments)
 *       ├── MarketAnalytics[] (per instrument)
 *       ├── OptionChainSnapshot[] (per instrument)
 *       ├── MarketStreamHealth
 *       └── TradingCockpit stream (scanner, execution, events)
 *
 * Golden Rule:
 *   Every widget reads from this provider.
 *   No widget fetches market data directly.
 *   No widget creates its own timer.
 *
 * ===============================================================
 */

import React, {
  createContext,
  useCallback,
  useEffect,
  useMemo,
  useRef,
  useState,
  type ReactNode,
} from "react";
import axios from "axios";
import { API_BASE } from "../../config/api";
import { CORE_INSTRUMENTS, type Instrument } from "../types/instrument";
import type { ConnectionState } from "../types/widget-state";
import type {
  MarketTick,
  MarketAnalytics,
  OptionChainSnapshot,
  OptionChainEntry,
  MarketStreamHealth,
} from "../types/feed";

// ── WebSocket URL resolution ──────────────────────────────────────

const INDEX_WS_URL =
  (typeof window !== "undefined" &&
    (window as unknown as { REACT_APP_WS_URL?: string }).REACT_APP_WS_URL) ||
  "ws://127.0.0.1:8000/api/v1/ws/index-stream";

const BOTLOG_WS_URL =
  (typeof window !== "undefined" &&
    (window as unknown as { REACT_APP_WS_URL?: string }).REACT_APP_WS_URL) ||
  "ws://localhost:8000/api/v2/ws/bot-log";

// ── HTTP poll interval (fallback when WebSocket is disconnected) ──

const POLL_INTERVAL_MS = 1000;
const STALE_AFTER_MS = 3000;
const DISCONNECTED_AFTER_MS = 10000;

// ── Context shape ─────────────────────────────────────────────────

export interface MarketStreamContextValue {
  /** Registered instruments. */
  instruments: Instrument[];

  /** Latest tick data for each instrument, keyed by instrument ID. */
  ticks: Record<string, MarketTick>;

  /** Latest analytics for each instrument, keyed by instrument ID. */
  analytics: Record<string, MarketAnalytics>;

  /** Latest option chain for each instrument, keyed by instrument ID. */
  optionChains: Record<string, OptionChainSnapshot>;

  /** Connection health summary. */
  health: MarketStreamHealth;

  /** Timestamp (epoch ms) of last received tick for each instrument. */
  lastTickAt: Record<string, number | null>;

  /** Timestamp (epoch ms) of last received analytics for each instrument. */
  lastAnalyticsAt: Record<string, number | null>;

  /** Monotonic sequence counter. */
  sequence: number;

  /** Time since last update in ms (for sag/age detection). */
  age: number;
}

const INITIAL_HEALTH: MarketStreamHealth = {
  connectionState: "disconnected",
  connectedAt: null,
  lastTickAt: null,
  lastHeartbeatAt: null,
  ticksReceived: 0,
  reconnectAttempts: 0,
  latencyMs: null,
};

const DEFAULT_CONTEXT: MarketStreamContextValue = {
  instruments: CORE_INSTRUMENTS,
  ticks: {},
  analytics: {},
  optionChains: {},
  health: INITIAL_HEALTH,
  lastTickAt: {},
  lastAnalyticsAt: {},
  sequence: 0,
  age: 0,
};

export const MarketStreamContext =
  createContext<MarketStreamContextValue>(DEFAULT_CONTEXT);

// ── Normalization helpers ─────────────────────────────────────────

function normalizeTick(value: unknown): MarketTick | null {
  if (!value || typeof value !== "object") return null;
  const c = value as Record<string, unknown>;
  const ltp = c.ltp ?? c.last_price;
  if (ltp === null || ltp === undefined || Number(ltp) <= 0) return null;
  return {
    instrumentId: String(c.instrumentId ?? c.symbol ?? ""),
    ltp: Number(ltp),
    change: c.change != null ? Number(c.change) : undefined,
    changePercent: c.changePercent != null ? Number(c.changePercent) : undefined,
    high: c.high != null ? Number(c.high) : undefined,
    low: c.low != null ? Number(c.low) : undefined,
    volume: Number(c.volume ?? 0),
    oi: Number(c.oi ?? 0),
    open: c.open != null ? Number(c.open) : undefined,
    prevClose: c.prevClose != null ? Number(c.prevClose) : undefined,
    timestamp: Number(c.timestamp ?? Date.now()),
    feedTimestamp: c.feedTimestamp != null ? Number(c.feedTimestamp) : undefined,
    sequence: c.sequence != null ? Number(c.sequence) : undefined,
    source: String(c.source ?? "ws"),
  };
}

function normalizeAnalytics(value: unknown): MarketAnalytics | null {
  if (!value || typeof value !== "object") return null;
  const c = value as Record<string, unknown>;
  const pcr = c.pcr ?? null;
  const maxPain = c.max_pain ?? null;
  const spot = c.spot ?? null;
  if (pcr === null && maxPain === null && spot === null && !c.sentiment && !c.regime) {
    return null;
  }
  return {
    instrumentId: String(c.instrumentId ?? c.symbol ?? ""),
    pcr: pcr === null ? null : Number(pcr),
    maxPain: maxPain === null ? null : Number(maxPain),
    atm: Number(c.atm ?? 0),
    spot: spot === null ? 0 : Number(spot),
    sentiment: String(c.sentiment ?? c.pcr_sentiment ?? c.flow_bias ?? "NEUTRAL"),
    regime: String(c.regime ?? c.expiry_state ?? "STABLE"),
    chainQuality: (c.chain_quality as Record<string, unknown>) || undefined,
    expiry: (c.expiry as string) ?? null,
    timestamp: Number(c.timestamp ?? Date.now()),
    source: String(c.source ?? "ws"),
  };
}

function normalizeOptionChain(value: unknown): OptionChainSnapshot | null {
  if (!value || typeof value !== "object") return null;
  const c = value as Record<string, unknown>;
  const chain = Array.isArray(c.chain) ? c.chain : [];
  if (!chain.length && c.atm === undefined && c.spot === undefined) {
    return null;
  }
  return {
    instrumentId: String(c.instrumentId ?? c.symbol ?? ""),
    atm: Number(c.atm ?? 0),
    spot: Number(c.spot ?? 0),
    pcr: c.pcr === null || c.pcr === undefined ? null : Number(c.pcr),
    maxPain: c.max_pain === null || c.max_pain === undefined ? null : Number(c.max_pain),
    expiry: (c.expiry as string) ?? null,
    chain: chain as OptionChainEntry[],
    timestamp: Number(c.timestamp ?? Date.now()),
    source: String(c.source ?? "ws"),
  };
}

// ── Provider component ────────────────────────────────────────────

export function MarketStreamProvider({ children }: { children: ReactNode }) {
  const [ticks, setTicks] = useState<Record<string, MarketTick>>({});
  const [analytics, setAnalytics] = useState<Record<string, MarketAnalytics>>({});
  const [optionChains, setOptionChains] = useState<Record<string, OptionChainSnapshot>>({});
  const [health, setHealth] = useState<MarketStreamHealth>(INITIAL_HEALTH);
  const [lastTickAt, setLastTickAt] = useState<Record<string, number | null>>({});
  const [lastAnalyticsAt, setLastAnalyticsAt] = useState<Record<string, number | null>>({});
  const [now, setNow] = useState(Date.now);
  const sequenceRef = useRef(0);
  const wsRef = useRef<WebSocket | null>(null);
  const reconnectTimerRef = useRef<ReturnType<typeof setTimeout> | null>(null);
  const pollIntervalRef = useRef<ReturnType<typeof setInterval> | null>(null);
  const tickTimerRef = useRef<ReturnType<typeof setInterval> | null>(null);

  // ── Tick every 1s for age computation ─────────────────────────
  useEffect(() => {
    tickTimerRef.current = setInterval(() => setNow(Date.now()), 1000);
    return () => {
      if (tickTimerRef.current) clearInterval(tickTimerRef.current);
    };
  }, []);

  // ── HTTP Polling Fallback ─────────────────────────────────────
  const startPolling = useCallback(() => {
    if (pollIntervalRef.current) return;

    const poll = async () => {
      try {
        const resp = await axios.get(`${API_BASE}/api/v1/market/index-cards`);
        const d = resp.data;
        const seq = ++sequenceRef.current;

        // ── Update ticks for all instruments ─────────────────────
        const instrumentIds = CORE_INSTRUMENTS.map((i) => i.id);
        const newTicks: Record<string, MarketTick> = {};
        const newLastTickAt: Record<string, number | null> = {};

        for (const id of instrumentIds) {
          const data = d[id]; // backend returns keys like "NIFTY", "BANKNIFTY", etc.
          if (data) {
            const tick = normalizeTick({ ...data, instrumentId: id, source: "poll", sequence: seq });
            if (tick) {
              newTicks[id] = tick;
              newLastTickAt[id] = Date.now();
            }
          }
        }

        if (Object.keys(newTicks).length > 0) {
          setTicks((prev) => ({ ...prev, ...newTicks }));
          setLastTickAt((prev) => ({ ...prev, ...newLastTickAt }));
        }

        // ── Update analytics ─────────────────────────────────────
        // The response might have per-symbol analytics under d.analytics or flat fields.
        // For backward compatibility, we attempt both.
        const analyticsData = d.analytics ?? {};
        const newAnalytics: Record<string, MarketAnalytics> = {};
        const newLastAnalyticsAt: Record<string, number | null> = {};

        // If analyticsData is an object with symbol keys, use that.
        // Otherwise, fallback to legacy niftyAnalytics / bankniftyAnalytics.
        if (analyticsData && typeof analyticsData === "object") {
          for (const [symbol, data] of Object.entries(analyticsData)) {
            const a = normalizeAnalytics({ ...(data as object), instrumentId: symbol, source: "poll" });
            if (a) {
              newAnalytics[symbol] = a;
              newLastAnalyticsAt[symbol] = Date.now();
            }
          }
        } else {
          // Legacy: look for niftyAnalytics, bankniftyAnalytics
          const niftyA = normalizeAnalytics({ ...d.niftyAnalytics, instrumentId: "NIFTY", source: "poll" });
          const bankniftyA = normalizeAnalytics({ ...d.bankniftyAnalytics, instrumentId: "BANKNIFTY", source: "poll" });
          if (niftyA) {
            newAnalytics.NIFTY = niftyA;
            newLastAnalyticsAt.NIFTY = Date.now();
          }
          if (bankniftyA) {
            newAnalytics.BANKNIFTY = bankniftyA;
            newLastAnalyticsAt.BANKNIFTY = Date.now();
          }
        }

        if (Object.keys(newAnalytics).length > 0) {
          setAnalytics((prev) => ({ ...prev, ...newAnalytics }));
          setLastAnalyticsAt((prev) => ({ ...prev, ...newLastAnalyticsAt }));
        }

        // ── Update option chains ─────────────────────────────────
        const chainData = d.option_chains ?? {};
        const newChains: Record<string, OptionChainSnapshot> = {};
        if (chainData && typeof chainData === "object") {
          for (const [symbol, data] of Object.entries(chainData)) {
            const chain = normalizeOptionChain({ ...(data as object), instrumentId: symbol, source: "poll" });
            if (chain) {
              newChains[symbol] = chain;
            }
          }
        } else {
          // Legacy: niftyOptionChain, bankniftyOptionChain
          const niftyC = normalizeOptionChain({ ...d.niftyOptionChain, instrumentId: "NIFTY", source: "poll" });
          const bankniftyC = normalizeOptionChain({ ...d.bankniftyOptionChain, instrumentId: "BANKNIFTY", source: "poll" });
          if (niftyC) newChains.NIFTY = niftyC;
          if (bankniftyC) newChains.BANKNIFTY = bankniftyC;
        }

        if (Object.keys(newChains).length > 0) {
          setOptionChains((prev) => ({ ...prev, ...newChains }));
        }
      } catch {
        // Polling is fallback — silently ignore errors
      }
    };

    poll();
    pollIntervalRef.current = setInterval(poll, POLL_INTERVAL_MS);
  }, []);

  const stopPolling = useCallback(() => {
    if (pollIntervalRef.current) {
      clearInterval(pollIntervalRef.current);
      pollIntervalRef.current = null;
    }
  }, []);

  // ── WebSocket Connection ──────────────────────────────────────
  const connectWebSocket = useCallback(() => {
    if (wsRef.current) {
      wsRef.current.close();
      wsRef.current = null;
    }

    let cancelled = false;
    const ws = new WebSocket(INDEX_WS_URL);
    wsRef.current = ws;

    ws.onopen = () => {
      if (cancelled) return;
      setHealth((prev) => ({
        ...prev,
        connectionState: "connected",
        connectedAt: Date.now(),
        lastHeartbeatAt: Date.now(),
        reconnectAttempts: 0,
      }));
      // Stop polling once WebSocket is connected
      stopPolling();
    };

    ws.onmessage = (event: MessageEvent) => {
      if (cancelled) return;
      try {
        const msg = JSON.parse(event.data);
        const seq = ++sequenceRef.current;

        if (msg.type === "snapshot") {
          // ── Snapshot: all indices ──────────────────────────────
          const indices = msg.indices ?? {};
          const newTicks: Record<string, MarketTick> = {};
          const newLastTickAt: Record<string, number | null> = {};

          for (const [symbol, data] of Object.entries(indices)) {
            const tick = normalizeTick({ ...(data as object), instrumentId: symbol, source: "ws", sequence: seq });
            if (tick) {
              newTicks[symbol] = tick;
              newLastTickAt[symbol] = Date.now();
            }
          }

          if (Object.keys(newTicks).length > 0) {
            setTicks((prev) => ({ ...prev, ...newTicks }));
            setLastTickAt((prev) => ({ ...prev, ...newLastTickAt }));
          }

          // ── Snapshot: analytics ────────────────────────────────
          const analyticsData = msg.analytics ?? {};
          const newAnalytics: Record<string, MarketAnalytics> = {};
          const newLastAnalyticsAt: Record<string, number | null> = {};
          for (const [symbol, data] of Object.entries(analyticsData)) {
            const a = normalizeAnalytics({ ...(data as object), instrumentId: symbol, source: "ws" });
            if (a) {
              newAnalytics[symbol] = a;
              newLastAnalyticsAt[symbol] = Date.now();
            }
          }
          if (Object.keys(newAnalytics).length > 0) {
            setAnalytics((prev) => ({ ...prev, ...newAnalytics }));
            setLastAnalyticsAt((prev) => ({ ...prev, ...newLastAnalyticsAt }));
          }

          // ── Snapshot: option chains ────────────────────────────
          const chainData = msg.option_chains ?? {};
          const newChains: Record<string, OptionChainSnapshot> = {};
          for (const [symbol, data] of Object.entries(chainData)) {
            const chain = normalizeOptionChain({ ...(data as object), instrumentId: symbol, source: "ws" });
            if (chain) {
              newChains[symbol] = chain;
            }
          }
          if (Object.keys(newChains).length > 0) {
            setOptionChains((prev) => ({ ...prev, ...newChains }));
          }

          setHealth((prev) => ({ ...prev, ticksReceived: prev.ticksReceived + 1 }));
          return;
        }

        if (msg.type === "tick") {
          const symbol = msg.symbol as string;
          const tickData = normalizeTick({ ...msg.data, instrumentId: symbol, source: "ws", sequence: seq });
          if (!tickData) return;

          const serverTs = msg.server_ts as number;
          const latencyMs = serverTs ? Math.round((Date.now() / 1000 - serverTs) * 1000) : null;

          setTicks((prev) => ({ ...prev, [symbol]: tickData }));
          setLastTickAt((prev) => ({ ...prev, [symbol]: Date.now() }));
          setHealth((prev) => ({
            ...prev,
            lastTickAt: Date.now(),
            ticksReceived: prev.ticksReceived + 1,
            latencyMs: latencyMs != null && latencyMs >= 0 ? latencyMs : prev.latencyMs,
          }));
          return;
        }

        if (msg.type === "heartbeat") {
          setHealth((prev) => ({ ...prev, lastHeartbeatAt: Date.now() }));
          return;
        }

        if (msg.type === "analytics_update") {
          const symbol = msg.symbol as string;
          const analyticsData = normalizeAnalytics({ ...msg.data, instrumentId: symbol, source: "ws" });
          if (!analyticsData) return;
          setAnalytics((prev) => ({ ...prev, [symbol]: analyticsData }));
          setLastAnalyticsAt((prev) => ({ ...prev, [symbol]: Date.now() }));
          return;
        }

        if (msg.type === "option_chain_update") {
          const symbol = msg.symbol as string;
          const chainData = normalizeOptionChain({ ...msg.data, instrumentId: symbol, source: "ws" });
          if (!chainData) return;
          setOptionChains((prev) => ({ ...prev, [symbol]: chainData }));
          return;
        }
      } catch {
        // Ignore malformed messages
      }
    };

    ws.onclose = () => {
      if (cancelled) return;
      wsRef.current = null;
      setHealth((prev) => ({
        ...prev,
        connectionState: "reconnecting",
        reconnectAttempts: prev.reconnectAttempts + 1,
      }));
      // Start polling fallback when WebSocket disconnects
      startPolling();

      // Auto-reconnect after 3s
      reconnectTimerRef.current = setTimeout(() => {
        connectWebSocket();
      }, 3000);
    };

    ws.onerror = () => {
      ws.close();
    };
  }, [startPolling, stopPolling]);

  // ── Initialize ────────────────────────────────────────────────
  useEffect(() => {
    startPolling();
    connectWebSocket();

    return () => {
      stopPolling();
      if (reconnectTimerRef.current) clearTimeout(reconnectTimerRef.current);
      if (wsRef.current) {
        wsRef.current.close();
        wsRef.current = null;
      }
    };
  }, [connectWebSocket, startPolling, stopPolling]);

  // ── Compute derived health state ──────────────────────────────
  const derivedConnectionState: ConnectionState = (() => {
    if (health.connectionState === "connected") {
      const lastUpdate = Math.max(
        health.lastTickAt ?? 0,
        health.lastHeartbeatAt ?? 0,
      );
      if (now - lastUpdate > DISCONNECTED_AFTER_MS) {
        return "disconnected";
      }
      return "connected";
    }
    return health.connectionState;
  })();

  // ── Compute age (time since last tick) ────────────────────────
  const latestTickTime = Math.max(
    ...Object.values(lastTickAt).filter((t): t is number => t !== null),
    0,
  );
  const age = latestTickTime > 0 ? now - latestTickTime : 0;

  // ── Context value ─────────────────────────────────────────────
  const contextValue = useMemo<MarketStreamContextValue>(
    () => ({
      instruments: CORE_INSTRUMENTS,
      ticks,
      analytics,
      optionChains,
      health: { ...health, connectionState: derivedConnectionState },
      lastTickAt,
      lastAnalyticsAt,
      sequence: sequenceRef.current,
      age,
    }),
    [ticks, analytics, optionChains, health, derivedConnectionState, lastTickAt, lastAnalyticsAt, age],
  );

  return (
    <MarketStreamContext.Provider value={contextValue}>
      {children}
    </MarketStreamContext.Provider>
  );
}