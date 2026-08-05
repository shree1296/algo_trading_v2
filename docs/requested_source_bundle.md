# Requested Source Bundle

This document consolidates the requested code files into a single markdown artifact.

---

## 1) frontend/src/dashboard_v2/Hooks/useTradingCockpitStream.ts

```ts
import { createContext, createElement, useContext, useEffect, useMemo, useRef, useState, type ReactNode } from "react";

export type StageStatus = "PENDING" | "RUNNING" | "PASS" | "FAIL";

type LogLevel = "INFO" | "SUCCESS" | "WARNING" | "ERROR";
type TradeStatus = "Running" | "Closed" | "Rejected" | "Cancelled";

type BotLogEvent = {
  timestamp: string;
  layer: string;
  stage: string;
  event: string;
  symbol: string;
  message: string;
  level: LogLevel;
  metadata?: Record<string, unknown>;
};

type ScannerCandidate = {
  /**
   * Canonical unique instrument identifier.
   *
   * Examples:
   * 260105
   * NIFTY-31JUL2026-25000-CE
   * RELIANCE-EQ
   */
  instrumentId: string;

  symbol: string;
  strike: string;
  side: string;
  probability: string;
  liquidity: string;
  brainScore: string;
  riskScore: string;
  /** Live market price from Layer 1 LIVE_QUOTES */
  ltp: string;
  /** Open interest from Layer 1 LIVE_QUOTES */
  oi: string;
  /** Trend direction (UP / DOWN / --) from FeatureEngine */
  trend: string;
  /** Human-readable strength label (e.g. "Very Strong", "Strong") */
  strength: string;
  status: StageStatus;
  eligible: boolean;
  strategy: string;
};

type ScannerStage = {
  label: string;
  status: StageStatus;
  timestamp?: string;
  detail?: string;
  latencyMs?: number;
};

export type ExecutionLogItem = {
  id: string;
  timestamp: string;
  symbol: string;
  stage: string;
  metric: string;
  value: string;
  status: StageStatus;
  reason?: string;
  latencyMs?: number;
};

export type TradeJourney = {
  id: string;
  time: string;
  symbol: string;
  side: string;
  strike: string;
  entry: string;
  exit: string;
  qty: string;
  /** PnL display string. Omitted/undefined when real PnL data is not yet available. */
  pnl?: string;
  /** Whether PnL is positive. Omitted/undefined when real PnL data is not yet available. */
  pnlPositive?: boolean;
  status: TradeStatus;
  latency: string;
  duration: string;
  steps: ExecutionLogItem[];
};

type PositionMonitor = {
  symbol: string;
  entry: string;
  current: string;
  pnl: string;
  stopLoss: string;
  target: string;
  trailingStop: string;
  greeks: string;
  probability: string;
  adaptiveConfidence: string;
  timeInTrade: string;
};

type TradingCockpitSnapshot = {
  connected: boolean;
  events: BotLogEvent[];
  scannerStages: ScannerStage[];
  scannerProgress: number;
  scannerRunning: boolean;
  candidates: ScannerCandidate[];
  eligibleCandidateCount: number;
  executionLog: ExecutionLogItem[];
  trades: TradeJourney[];
  position: PositionMonitor | null;
};

const MAX_EVENTS = 500;
const SCANNER_STAGES = [
  "Market Open",
  "Loading Watchlist",
  "Downloading Spot Prices",
  "Running Market Regime Engine",
  "Running Trend Filter",
  "Running Momentum Engine",
  "Running Volume Filter",
  "Running Liquidity Filter",
  "Running Option Chain Analyzer",
  "Computing Greeks",
  "Running Probability Engine",
  "Running Brain Engine",
  "Adaptive AI Validation",
  "Risk Engine Validation",
  "Capital Allocation",
  "Position Size",
  "Broker Validation",
  "Order Execution",
  "Order Confirmation",
  "Position Monitor",
  "Exit Engine",
];

const WS_URL =
  (typeof window !== "undefined" &&
    (window as unknown as { REACT_APP_WS_URL?: string }).REACT_APP_WS_URL) ||
  "ws://localhost:8000/api/v2/ws/bot-log";

function text(value: unknown, fallback = "--"): string {
  if (typeof value === "string" && value.trim()) return value;
  if (typeof value === "number" && isFinite(value)) return String(value);
  return fallback;
}

function numberValue(value: unknown): number | null {
  if (typeof value === "number" && isFinite(value)) return value;
  if (typeof value === "string") {
    const parsed = Number(value.replace(/[^0-9.-]/g, ""));
    return isFinite(parsed) ? parsed : null;
  }
  return null;
}

function pct(value: unknown): string {
  const n = numberValue(value);
  if (n == null) return "--";
  return `${n.toFixed(n % 1 === 0 ? 0 : 1)}%`;
}

function price(value: unknown): string {
  const n = numberValue(value);
  if (n == null) return "--";
  return n.toLocaleString("en-IN", { maximumFractionDigits: 2 });
}

function timeOf(ts: string): string {
  const d = new Date(ts);
  if (isNaN(d.getTime())) return "--:--:--";
  return d.toLocaleTimeString("en-IN", {
    hour: "2-digit",
    minute: "2-digit",
    second: "2-digit",
    hour12: false,
  });
}

function statusFromEvent(evt: BotLogEvent): StageStatus {
  const raw = `${evt.level} ${evt.message} ${evt.event}`.toUpperCase();
  if (raw.includes("FAIL") || raw.includes("REJECT") || evt.level === "ERROR") return "FAIL";
  if (raw.includes("PASS") || raw.includes("APPROVED") || raw.includes("FILLED") || evt.level === "SUCCESS") return "PASS";
  if (raw.includes("RUNNING") || raw.includes("START") || raw.includes("SUBMITTED")) return "RUNNING";
  return "RUNNING";
}

function stageLabel(evt: BotLogEvent): string {
  const event = evt.event.toUpperCase();
  const stage = `${evt.stage || evt.message}`.toUpperCase();
  if (event.includes("MARKET_OPEN")) return "Market Open";
  if (event.includes("SCAN_STARTED")) return "Loading Watchlist";
  if (event.includes("TICK") || stage.includes("MARKET FEED")) return "Downloading Spot Prices";
  if (event.includes("OPTION_CHAIN")) return "Running Option Chain Analyzer";
  if (stage.includes("GREEK")) return "Computing Greeks";
  if (event.includes("SCANNER") || stage.includes("SCANNER")) return text(evt.message, "Scanner Progress");
  if (event.includes("FEATURE")) return "Running Market Regime Engine";
  if (event.includes("PROBABILITY")) return "Running Probability Engine";
  if (event.includes("SIGNAL")) return "Running Brain Engine";
  if (event.includes("AUTO_TRADING") || stage.includes("ADAPTIVE")) return "Adaptive AI Validation";
  if (event.includes("RISK")) return "Risk Engine Validation";
  if (event.includes("CAPITAL")) return "Capital Allocation";
  if (event.includes("EXECUTION_CREATED")) return "Order Execution";
  if (event.includes("ORDER_EXECUTED")) return "Order Confirmation";
  if (event.includes("POSITION")) return "Position Monitor";
  return text(evt.stage || evt.message, "Engine Stage");
}

function candidateFromEvent(evt: BotLogEvent): ScannerCandidate | null {
  const event = evt.event.toUpperCase();
  const metadata = evt.metadata || {};
  if (!event.includes("CANDIDATE") && !event.includes("SIGNAL") && !event.includes("PROBABILITY")) return null;

  const scanner =
    ((evt as any).scanner &&
      typeof (evt as any).scanner === "object")
      ? (evt as any).scanner
      : (
          metadata.scanner &&
          typeof metadata.scanner === "object"
            ? metadata.scanner
            : {}
        );

  const probability =
    (evt as any).probability ??
    metadata.probability ??
    (evt as any).win_probability ??
    metadata.win_probability ??
    (evt as any).score ??
    metadata.score ??
    (evt as any).confidence ??
    metadata.confidence;

  const riskScore = metadata.riskScore ?? metadata.risk_score ?? metadata.risk;
  const status = statusFromEvent(evt);

  const symbol = text(metadata.symbol ?? evt.symbol, "UNKNOWN");
  const strike = text(scanner?.strike ?? metadata.strike ?? metadata.selected_strike ?? metadata.strikePrice);
  const side = text(scanner?.option_type ?? metadata.side ?? metadata.option_type ?? metadata.optionType ?? metadata.action, "--").replace("BUY_", "");
  const expiry = text(scanner?.expiry ?? metadata.expiry ?? metadata.expiry_date ?? metadata.expiryDate);

  const instrumentId = text(
    metadata.instrumentId ??
    metadata.instrument_id ??
    metadata.instrumentToken ??
    metadata.instrument_token ??
    metadata.securityId ??
    metadata.security_id ??
    metadata.exchangeInstrumentId ??
    metadata.exchange_instrument_id ??
    scanner?.id ??
    scanner?.instrument_token ??
    scanner?.security_id ??
    scanner?.tradingSymbol ??
    scanner?.tradingsymbol ??
    metadata.tradingSymbol ??
    metadata.tradingsymbol ??
    `${symbol}-${expiry}-${strike}-${side}`,
    "UNKNOWN"
  );

  const ltp =
    (evt as any).ltp ??
    metadata.ltp ??
    "--";
  const oi =
    (evt as any).oi ??
    metadata.oi ??
    "--";
  const trend =
    (evt as any).trend ??
    metadata.trend ??
    "--";
  const strengthLabel =
    (evt as any).strength_label ??
    metadata.strength_label ??
    "--";

  return {
    instrumentId,
    symbol,
    strike,
    side,
    probability: pct(probability),
    liquidity: text(metadata.liquidity ?? metadata.liquidity_score ?? metadata.spread_pct),
    brainScore: pct(
      (evt as any).brain_score ??
      (evt as any).brainScore ??
      metadata.brain_score ??
      metadata.brainScore ??
      (evt as any).confidence ??
      metadata.confidence
    ),
    riskScore: pct(riskScore),
    ltp: text(ltp, "--"),
    oi: text(oi, "--"),
    trend: text(trend, "--"),
    strength: text(strengthLabel, "--"),
    status,
    eligible: status !== "FAIL" && (numberValue(probability) ?? 0) >= 60,
    strategy: text(
      metadata.strategy ??
      metadata.strategy_name ??
      scanner?.name ??
      scanner?.id ??
      metadata.scanner ??
      metadata.engine,
      "--"
    ),
  };
}

function lifecycleMessage(evt: BotLogEvent): string | null {
  const event = evt.event.toUpperCase();
  const msg = evt.message.toUpperCase();

  if (
    event.includes("SCANNER_PROGRESS") ||
    event.includes("TICK_UPDATE") ||
    event.includes("CANDIDATE_PROGRESS") ||
    event.includes("PROGRESS_EVENT")
  ) {
    return null;
  }

  if (event.includes("SCAN_STARTED") || msg.includes("SCAN STARTED")) {
    return "Scanner Started";
  }
  if (event.includes("MARKET_OPEN")) {
    return "Market Opened";
  }
  if (event.includes("CANDIDATE") && !statusFromEvent(evt).includes("FAIL")) {
    const sym = evt.symbol !== "--" ? evt.symbol : evt.metadata?.symbol ?? evt.metadata?.strike ?? "";
    return sym ? `Candidate Found\n${sym}` : "Candidate Found";
  }
  if (event.includes("CANDIDATE_REJECTED") || (event.includes("CANDIDATE") && statusFromEvent(evt) === "FAIL")) {
    const metadata = evt.metadata || {};
    const stage = text(metadata.stage ?? metadata.failed_stage ?? "");
    const reason = text(metadata.reason ?? metadata.reasons ?? "");
    const actual = text(metadata.actual ?? metadata.actual_value ?? "");
    const threshold = text(metadata.threshold ?? metadata.threshold_value ?? "");
    let rejectionMsg = "Candidate Rejected";
    if (stage) rejectionMsg += `\nStage: ${stage}`;
    if (reason) rejectionMsg += `\nReason: ${reason}`;
    if (actual) rejectionMsg += `\nActual: ${actual}`;
    if (threshold) rejectionMsg += `\nThreshold: ${threshold}`;
    return rejectionMsg;
  }
  if (msg.includes("SCANNING") || event.includes("SCAN_")) {
    const sym = evt.symbol !== "--" ? evt.symbol : evt.metadata?.symbol ?? "";
    return sym ? `Scanning ${sym}` : "Scanning";
  }
  if (event.includes("PROBABILITY") || msg.includes("PROBABILITY")) {
    const prob = evt.metadata?.probability ?? evt.metadata?.score ?? evt.metadata?.confidence;
    if (statusFromEvent(evt) === "FAIL") {
      const val = prob ? `\nProbability: ${prob}%` : "";
      return `Probability FAIL${val}`;
    }
    const val = prob ? `\n${prob}%` : "";
    return `Probability PASS${val}`;
  }
  if (event.includes("BRAIN") || event.includes("SIGNAL") || msg.includes("BRAIN") || msg.includes("SIGNAL")) {
    const score = evt.metadata?.brainScore ?? evt.metadata?.brain_score ?? evt.metadata?.confidence ?? evt.metadata?.score;
    const passed = statusFromEvent(evt) !== "FAIL";
    if (passed) {
      const val = score ? `\n${score}%` : "";
      return `Brain PASS${val}`;
    }
    const val = score ? `\nScore: ${score}` : "";
    return `Brain FAIL${val}`;
  }
  if (event.includes("LIQUIDITY") || msg.includes("LIQUIDITY")) {
    const passed = statusFromEvent(evt) !== "FAIL";
    return passed ? "Liquidity PASS" : "Liquidity FAIL";
  }
  if (event.includes("RISK") || msg.includes("RISK")) {
    const passed = statusFromEvent(evt) !== "FAIL";
    return passed ? "Risk PASS" : "Risk FAIL";
  }
  if (event.includes("ADAPTIVE") || msg.includes("ADAPTIVE")) {
    const passed = statusFromEvent(evt) !== "FAIL";
    return passed ? "Adaptive PASS" : "Adaptive FAIL";
  }
  if (event.includes("ORDER_SUBMITTED") || event.includes("EXECUTION_CREATED") || msg.includes("ORDER SUBMITTED")) {
    return "Order Submitted";
  }
  if (event.includes("BROKER_ACK") || event.includes("BROKER") || msg.includes("BROKER ACK")) {
    return "Broker ACK";
  }
  if (event.includes("EXCHANGE_FILLED") || event.includes("ORDER_EXECUTED") || event.includes("FILLED") || msg.includes("EXCHANGE FILLED")) {
    return "Exchange Filled";
  }
  if (event.includes("POSITION_OPENED") || (event.includes("POSITION") && msg.includes("OPENED"))) {
    return "Position Opened";
  }
  if (event.includes("TRAILING_STOP") || event.includes("TRAILING") || msg.includes("TRAILING STOP")) {
    return "Trailing Stop Updated";
  }
  if (event.includes("TARGET_HIT") || event.includes("TARGET") || msg.includes("TARGET")) {
    return "Target Hit";
  }
  if (event.includes("TRADE_CLOSED") || event.includes("CLOSED") || event.includes("EXIT") || msg.includes("TRADE CLOSED")) {
    const pnl = evt.metadata?.pnl ?? evt.metadata?.realized_pnl ?? evt.metadata?.profit;
    const val = pnl ? `\nPnL ₹${Number(pnl).toLocaleString("en-IN", { maximumFractionDigits: 2 })}` : "";
    return `Trade Closed${val}`;
  }

  return null;
}

function logItemFromEvent(evt: BotLogEvent, index: number): ExecutionLogItem | null {
  const label = stageLabel(evt);
  const status = statusFromEvent(evt);
  const metadata = evt.metadata || {};

  const lifecycleMsg = lifecycleMessage(evt);
  if (lifecycleMsg === null) {
    return null;
  }

  const isTradingStage =
    /LIQUIDITY|OPTION|GREEK|PROBABILITY|BRAIN|ADAPTIVE|RISK|CAPITAL|POSITION SIZE|BROKER|ORDER|FILL|POSITION|EXIT|SCANNER|SCAN|CANDIDATE|TRADE|TARGET|STOP/.test(label.toUpperCase()) ||
    /RISK|ORDER|EXECUTION|POSITION|SIGNAL|PROBABILITY|AUTO_TRADING|SCAN|CANDIDATE|BROKER|FILL|TARGET|STOP|TRADE/.test(evt.event.toUpperCase());

  if (!isTradingStage) return null;

  const latencyMs = numberValue(metadata.latencyMs ?? metadata.latency_ms ?? metadata.latency);

  return {
    id: `${evt.timestamp}-${index}`,
    timestamp: evt.timestamp,
    symbol: text(metadata.symbol ?? evt.symbol),
    stage: lifecycleMsg?.split('\n')[0] ?? label,
    metric: lifecycleMsg?.replace(/\n/g, ' | ') ?? text(metadata.reason ?? evt.message, evt.event),
    value: text(metadata.value ?? metadata.probability ?? metadata.confidence ?? metadata.price ?? metadata.order_id ?? metadata.orderId),
    status,
    reason: status === "FAIL" ? lifecycleMsg?.replace(/\n/g, ' | ') ?? text(metadata.reason ?? metadata.reasons ?? evt.message, "Validation failed") : undefined,
    latencyMs: latencyMs ?? undefined,
  };
}

function deriveScannerStages(events: BotLogEvent[]): ScannerStage[] {
  const stages = SCANNER_STAGES.map<ScannerStage>((label) => ({ label, status: "PENDING" }));
  let latestIndex = -1;

  events.forEach((evt) => {
    const label = stageLabel(evt);
    const idx = stages.findIndex((stage) => label.toUpperCase().includes(stage.label.toUpperCase()) || stage.label.toUpperCase().includes(label.toUpperCase()));
    if (idx < 0) return;
    latestIndex = Math.max(latestIndex, idx);
    stages[idx] = {
      ...stages[idx],
      status: statusFromEvent(evt),
      timestamp: evt.timestamp,
      detail: evt.message,
      latencyMs: numberValue(evt.metadata?.latencyMs ?? evt.metadata?.latency_ms) ?? undefined,
    };
  });

  return stages.map((stage, idx) => {
    if (idx < latestIndex && stage.status !== "FAIL") return { ...stage, status: "PASS" };
    if (idx === latestIndex && stage.status === "PENDING") return { ...stage, status: "RUNNING" };
    return stage;
  });
}

function deriveTrades(items: ExecutionLogItem[]): TradeJourney[] {
  const bySymbol = new Map<string, ExecutionLogItem[]>();
  items.forEach((item) => {
    const key = item.symbol === "--" ? "SYSTEM" : item.symbol;
    bySymbol.set(key, [...(bySymbol.get(key) || []), item]);
  });

  return Array.from(bySymbol.entries())
    .map(([symbol, steps], idx) => {
      const last = steps[steps.length - 1];
      const rejected = steps.some((step) => step.status === "FAIL");
      const filled = steps.some((step) => /FILL|CONFIRM|POSITION/.test(step.stage.toUpperCase()));
      const closed = steps.some((step) => /EXIT|CLOSED|TARGET|STOP/.test(step.stage.toUpperCase()));
      const latency = steps.map((step) => step.latencyMs).find((v): v is number => typeof v === "number");
      const entryStep = steps.find((step) => /FILL|ORDER|ENTRY/.test(step.stage.toUpperCase()));
      const exitStep = steps.find((step) => /EXIT|CLOSED|TARGET|STOP/.test(step.stage.toUpperCase()));
      const status: TradeStatus = rejected ? "Rejected" : closed ? "Closed" : "Running";
      return {
        id: `${symbol}-${idx}`,
        time: timeOf(last.timestamp),
        symbol,
        side: "--",
        strike: text((last.value.match(/\d{4,6}/) || [])[0]),
        entry: entryStep ? price(entryStep.value) : "--",
        exit: exitStep ? price(exitStep.value) : "--",
        qty: "--",
        status,
        latency: latency == null ? "--" : `${latency} ms`,
        duration: filled && !closed ? "Live" : "--",
        steps,
      };
    })
    .sort((a, b) => b.time.localeCompare(a.time))
    .slice(0, 30);
}

function derivePosition(trades: TradeJourney[]): PositionMonitor | null {
  const running = trades.find((trade) => trade.status === "Running" && trade.symbol !== "SYSTEM");
  if (!running) return null;
  return {
    symbol: running.symbol,
    entry: running.entry,
    current: running.exit === "--" ? "--" : running.exit,
    pnl: running.pnl ?? "--",
    stopLoss: "--",
    target: "--",
    trailingStop: "--",
    greeks: "--",
    probability: "--",
    adaptiveConfidence: "--",
    timeInTrade: running.duration,
  };
}

function useTradingCockpitSource(): TradingCockpitSnapshot {
  const [events, setEvents] = useState<BotLogEvent[]>([]);
  const [connected, setConnected] = useState(false);
  const wsRef = useRef<WebSocket | null>(null);

  useEffect(() => {
    let cancelled = false;
    let reconnectTimer: ReturnType<typeof setTimeout> | undefined;

    function connect() {
      const ws = new WebSocket(WS_URL);
      wsRef.current = ws;

      ws.onopen = () => {
        if (cancelled) return;
        setConnected(true);
      };
      ws.onmessage = (msg: MessageEvent) => {
        if (cancelled) return;
        try {
          const data = JSON.parse(msg.data);
          if (data.type === "replay" && Array.isArray(data.events)) {
            setEvents(data.events.slice(-MAX_EVENTS) as BotLogEvent[]);
            return;
          }
          if (data.type === "event" && data.data) {
            setEvents((prev) => [...prev, data.data as BotLogEvent].slice(-MAX_EVENTS));
          }
        } catch {
          return;
        }
      };
      ws.onclose = () => {
        if (cancelled) return;
        setConnected(false);
        wsRef.current = null;
        reconnectTimer = setTimeout(() => {
          if (!cancelled) connect();
        }, 3000);
      };
      ws.onerror = () => {
        if (!cancelled) ws.close();
      };
    }

    connect();

    return () => {
      cancelled = true;
      if (reconnectTimer) clearTimeout(reconnectTimer);
      wsRef.current?.close();
      wsRef.current = null;
    };
  }, []);

  return useMemo<TradingCockpitSnapshot>(() => {
    const scannerStages = deriveScannerStages(events);

    const candidateMap = new Map<string, ScannerCandidate>();

    events.forEach((evt) => {
      const c = candidateFromEvent(evt);
      if (!c) return;

      const existing = candidateMap.get(c.instrumentId);

      if (!existing) {
        candidateMap.set(c.instrumentId, c);
        return;
      }

      candidateMap.set(c.instrumentId, {
        ...existing,

        probability:
          c.probability !== "--"
            ? c.probability
            : existing.probability,

        brainScore:
          c.brainScore !== "--"
            ? c.brainScore
            : existing.brainScore,

        riskScore:
          c.riskScore !== "--"
            ? c.riskScore
            : existing.riskScore,

        liquidity:
          c.liquidity !== "--"
            ? c.liquidity
            : existing.liquidity,

        ltp:
          c.ltp !== "--"
            ? c.ltp
            : existing.ltp,

        oi:
          c.oi !== "--"
            ? c.oi
            : existing.oi,

        trend:
          c.trend !== "--"
            ? c.trend
            : existing.trend,

        strength:
          c.strength !== "--"
            ? c.strength
            : existing.strength,

        strategy:
          c.strategy !== "--"
            ? c.strategy
            : existing.strategy,

        status: c.status,
        eligible: c.eligible || existing.eligible,
      });
    });

    const candidates =
      Array.from(candidateMap.values())
        .slice(-15)
        .reverse();

    const executionLog = events.map(logItemFromEvent).filter((item): item is ExecutionLogItem => item !== null).slice(-80);
    const trades = deriveTrades(executionLog);
    const position = derivePosition(trades);
    const completed = scannerStages.filter((stage) => stage.status === "PASS").length;
    const running = scannerStages.some((stage) => stage.status === "RUNNING");

    return {
      connected,
      events,
      scannerStages,
      scannerProgress: Math.round((completed / scannerStages.length) * 100),
      scannerRunning: running,
      candidates,
      eligibleCandidateCount: candidates.filter((candidate) => candidate.eligible).length,
      executionLog: executionLog.slice().reverse(),
      trades,
      position,
    };
  }, [connected, events]);
}

const TradingCockpitContext = createContext<TradingCockpitSnapshot | null>(null);

function TradingCockpitProvider({ children }: { children: ReactNode }) {
  const snapshot = useTradingCockpitSource();
  return createElement(TradingCockpitContext.Provider, { value: snapshot }, children);
}

export function useTradingCockpitStream() {
  const snapshot = useContext(TradingCockpitContext);
  if (snapshot === null) {
    return useTradingCockpitSource();
  }
  return snapshot;
}

export { timeOf };
```

---

## 2) frontend/src/dashboard_v2/Hooks/useDashboardRefreshManager.ts

```ts
import { useEffect, useRef } from 'react';

export const DASHBOARD_REFRESH_EVENT = 'dashboard-refresh';

// Centralized dashboard refresh scheduler. All dashboard hooks should
// subscribe to the refresh event so only one timer is active.
export function useDashboardRefreshManager() {
  const intervalIdRef = useRef<number | null>(null);

  useEffect(() => {
    const tick = () => {
      window.dispatchEvent(
        new CustomEvent(DASHBOARD_REFRESH_EVENT, {
          detail: { timestamp: Date.now() },
        })
      );
    };

    intervalIdRef.current = window.setInterval(tick, 1000);

    return () => {
      if (intervalIdRef.current !== null) {
        window.clearInterval(intervalIdRef.current);
        intervalIdRef.current = null;
      }
    };
  }, []);
}

export function useDashboardRefreshListener(callback: () => void) {
  useEffect(() => {
    const listener = () => callback();
    window.addEventListener(DASHBOARD_REFRESH_EVENT, listener);
    return () => {
      window.removeEventListener(DASHBOARD_REFRESH_EVENT, listener);
    };
  }, [callback]);
}
```

---

## 3) frontend/src/dashboard_v2/Services/dashboardApi.ts

```ts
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
```

---

## 4) backend_v2/core/current_decision_service.py

```py
"""CurrentDecisionService — single source of truth for the current trading decision.

This service maintains a state machine that transitions through the trading
pipeline. It subscribes to existing EventBus events published by the layer
managers and updates its internal state accordingly.

CRITICAL RULES:
  - Never reads from SignalManager._cache, RiskManager._cache, etc. directly.
  - Never invents data — only reflects what layers have published.
  - Resets completely on terminal events (MARKET_CLOSE, POSITION_CLOSED).
  - Is an observer only — layers do not know this service exists.

WORKSTREAM 0 — DATA OWNERSHIP:
  Every field maps to exactly one backend owner, one EventBus producer,
  one API endpoint, one hook, and one UI component. No derived values.
"""

from __future__ import annotations

import asyncio
import logging
import time
from datetime import datetime, timezone
from typing import Any, Callable

from backend_v2.core.event_bus import event_bus
from backend_v2.core.engine_trace import market_session_status

logger = logging.getLogger(__name__)

# ──────────────────────────────────────────────
# State machine constants
# ──────────────────────────────────────────────
STATE_MARKET_CLOSED = "MARKET_CLOSED"
STATE_WAITING = "WAITING"
STATE_SCANNING = "SCANNING"
STATE_ANALYZING = "ANALYZING"
STATE_SIGNAL_READY = "SIGNAL_READY"
STATE_RISK_RUNNING = "RISK_RUNNING"
STATE_RISK_PASS = "RISK_PASS"
STATE_RISK_FAIL = "RISK_FAIL"
STATE_ADAPTIVE_PASS = "ADAPTIVE_PASS"
STATE_ADAPTIVE_FAIL = "ADAPTIVE_FAIL"
STATE_AUTO_APPROVED = "AUTO_APPROVED"
STATE_AUTO_BLOCKED = "AUTO_BLOCKED"
STATE_ORDER_SUBMITTED = "ORDER_SUBMITTED"
STATE_POSITION_OPEN = "POSITION_OPEN"
STATE_POSITION_CLOSED = "POSITION_CLOSED"
STATE_STALE = "STALE"  # transient state before resetting

SIGNAL_TIMEOUT_SECONDS = 300  # 5 minutes
STALE_DISPLAY_SECONDS = 2    # time to show STALE status before reset

# ── Authoritative pipeline stage order (backend-owned) ──────────
# Mirrors the Trading Cockpit 9-step pipeline. Statuses are derived
# ONLY from the state-machine fields owned by this service.
PIPELINE_STAGES: list[dict[str, str]] = [
    {"id": "scorer", "label": "Scorer"},
    {"id": "probability", "label": "Probability"},
    {"id": "brain", "label": "Brain"},
    {"id": "signal", "label": "Signal"},
    {"id": "risk", "label": "Risk"},
    {"id": "liquidity", "label": "Liquidity"},
    {"id": "capital", "label": "Capital"},
    {"id": "execution", "label": "Execution"},
    {"id": "broker", "label": "Broker"},
]


class CurrentDecisionService:
    """Service that maintains the authoritative current decision state.

    Subscribes to EventBus events and manages state transitions.
    Provides a simple `get_current()` method for the REST router.
    """

    def __init__(self) -> None:
        self._state = STATE_WAITING
        self._symbol: str = "—"
        self._instrument: dict[str, Any] | None = None
        self._action: str | None = "WAITING"
        self._probability: float | None = None
        self._confidence: float | None = None
        self._risk_status: str = "--"
        self._adaptive_status: str = "--"
        self._execution_status: str = "--"
        self._institutional_reasons: list[dict[str, Any]] = []
        self._signal_timestamp: str | None = None
        self._signal_id: str | None = None
        self._market_status: str = "UNKNOWN"
        self._last_event_time: float | None = None
        self._last_updated: datetime | None = None
        self._state_changed_at: datetime = datetime.now(timezone.utc)

        # Rejection metadata fields
        self._rejected_by: str | None = None
        self._rejection_reason: str | None = None
        self._rejection_rule: str | None = None
        self._trace_id: str | None = None

        # Stale flag for signal expiry
        self._stale: bool = False

        # ── Aggregated runtime fields (observer-only, never computed) ──
        self._brain_score: float | None = None
        self._scanner_score: float | None = None
        self._liquidity: str = "--"
        self._latency_ms: float | None = None
        self._event_name: str | None = None
        self._pipeline: list[dict[str, Any]] = []

        self._subscriptions: dict[str, Callable[..., Any]] = {}
        self._started = False

    def _touch(self) -> None:
        """Update last_event_time and last_updated to now."""
        now = datetime.now(timezone.utc)
        self._last_event_time = now.timestamp()
        self._last_updated = now
        self._stale = False  # any new event clears staleness

    def _set_state(self, state: str) -> None:
        """Transition to a new state, updating state_changed_at if changed."""
        if self._state != state:
            self._state = state
            self._state_changed_at = datetime.now(timezone.utc)

    def _derive_status(self) -> str:
        """
        Runtime status for frontend rendering.

        Returns:
            CONNECTING | OFFLINE | MARKET_CLOSED | PROCESSING | LIVE | STALE | ERROR
        """
        market = market_session_status()

        if market["status"] == "CLOSED":
            return "MARKET_CLOSED"

        if self._market_status == "OFFLINE" or self._market_status == "DEGRADED":
            return "OFFLINE"

        if self._last_updated is None:
            return "CONNECTING"

        if self._stale:
            return "STALE"

        if self._state in (
            STATE_WAITING,
            STATE_SCANNING,
            STATE_ANALYZING,
            STATE_RISK_RUNNING,
        ):
            return "PROCESSING"

        if self._state in (
            STATE_SIGNAL_READY,
            STATE_RISK_PASS,
            STATE_AUTO_APPROVED,
            STATE_ORDER_SUBMITTED,
            STATE_POSITION_OPEN,
            STATE_RISK_FAIL,
            STATE_ADAPTIVE_FAIL,
            STATE_AUTO_BLOCKED,
        ):
            return "LIVE"

        return "PROCESSING"

    def _build_pipeline(self) -> list[dict[str, Any]]:
        """Build the 9-stage pipeline status from the current state machine.

        Each stage status is derived from ONE authoritative field:
          - 'scorer':     completed if scanner_score is set
          - 'probability': completed if probability is set
          - 'brain':       completed if brain_score is set
          - 'signal':      completed if action is BUY_CALL/BUY_PUT
          - 'risk':        completed if risk_status == PASS, rejected if FAIL
          - 'liquidity':   completed if liquidity == PASS, rejected if FAIL
          - 'capital':     completed if execution_status == CAPITAL_APPROVED
          - 'execution':   completed if state >= ORDER_SUBMITTED
          - 'broker':      completed if state == POSITION_OPEN
        """
        from copy import deepcopy

        stages = deepcopy(PIPELINE_STAGES)
        for stage in stages:
            stage["status"] = "waiting"

        # Scorer — completed when scanner_score is populated
        if self._scanner_score is not None:
            stages[0]["status"] = "completed"

        # Probability — completed when probability is populated
        if self._probability is not None:
            stages[1]["status"] = "completed"

        # Brain — completed when brain_score is populated
        if self._brain_score is not None:
            stages[2]["status"] = "completed"

        # Signal — completed when action is actionable
        if self._action in ("BUY_CALL", "BUY_PUT"):
            stages[3]["status"] = "completed"
        elif self._state in (STATE_ANALYZING,):
            stages[3]["status"] = "running"

        # Risk — completed/rejected based on risk_status
        if self._risk_status == "PASS":
            stages[4]["status"] = "completed"
        elif self._risk_status == "FAIL":
            stages[4]["status"] = "rejected"
        elif self._risk_status == "RUNNING":
            stages[4]["status"] = "running"

        # Liquidity — completed/rejected based on liquidity
        if self._liquidity == "PASS":
            stages[5]["status"] = "completed"
        elif self._liquidity == "FAIL":
            stages[5]["status"] = "rejected"

        # Capital — completed when execution_status indicates capital approved
        if self._execution_status == "CAPITAL_APPROVED" or self._state in (STATE_ORDER_SUBMITTED, STATE_POSITION_OPEN, STATE_POSITION_CLOSED):
            stages[6]["status"] = "completed"
        elif self._adaptive_status == "FAIL" or self._state == STATE_AUTO_BLOCKED:
            stages[6]["status"] = "rejected"

        # Execution — completed when order submitted or beyond
        if self._state in (STATE_ORDER_SUBMITTED, STATE_POSITION_OPEN, STATE_POSITION_CLOSED):
            stages[7]["status"] = "completed"

        # Broker — completed when position is open
        if self._state == STATE_POSITION_OPEN:
            stages[8]["status"] = "completed"

        # Mark the current running stage if not completed
        running_indices = [i for i, s in enumerate(stages) if s["status"] == "running"]
        if not running_indices:
            completed_indices = [i for i, s in enumerate(stages) if s["status"] == "completed"]
            next_waiting = max(completed_indices) + 1 if completed_indices else 0
            if next_waiting < len(stages) and stages[next_waiting]["status"] == "waiting":
                stages[next_waiting]["status"] = "running"

        return stages

    @staticmethod
    def _normalize_instrument(raw: dict[str, Any] | None) -> dict[str, Any] | None:
        """Normalize instrument dict to camelCase keys for frontend.

        Maps snake_case fields from the contracts module to the
        camelCase fields expected by the UI. Also adds a 'layer' field
        derived from the asset_class or instrument_type.
        """
        if not raw:
            return None

        normalized: dict[str, Any] = {
            "id": raw.get("id"),
            "symbol": raw.get("symbol"),
            "tradingSymbol": raw.get("tradingsymbol") or raw.get("trading_symbol") or raw.get("symbol"),
            "exchange": raw.get("exchange"),
            "segment": raw.get("segment"),
            "instrumentType": raw.get("instrument_type"),
            "assetClass": raw.get("asset_class"),
            "instrumentToken": raw.get("instrument_token"),
            "securityId": raw.get("security_id"),
            "exchangeToken": raw.get("exchange_token"),
            "expiry": raw.get("expiry"),
            "strike": raw.get("strike"),
            "optionType": raw.get("option_type"),
            "lotSize": raw.get("lot_size"),
            "tickSize": raw.get("tick_size"),
            "broker": raw.get("broker"),
            "layer": 3,  # Default layer; specific engines may override
        }

        instr_type = (raw.get("instrument_type") or "").upper()
        asset_class = (raw.get("asset_class") or "").upper()
        if "OPTION" in instr_type or "OPTION" in asset_class:
            normalized["layer"] = 3
        elif "FUTURE" in instr_type or "FUTURE" in asset_class:
            normalized["layer"] = 3
        elif "EQUITY" in instr_type or "EQUITY" in asset_class:
            normalized["layer"] = 1

        for key in list(normalized.keys()):
            if normalized[key] is None:
                normalized[key] = ""

        return normalized

    def get_current(self) -> dict[str, Any]:
        """Return the current decision state as a dict (for REST router).

        Fields match what the frontend expects, with added state field.
        Every value is an observed event field — nothing is computed.
        """
        now = datetime.now(timezone.utc)
        market = market_session_status()

        decision_age_ms: float | None = None
        state_age_ms: float | None = None

        if self._last_updated is not None:
            age_delta = (now - self._last_updated).total_seconds()
            decision_age_ms = round(age_delta * 1000, 2)
        if self._state_changed_at is not None:
            state_delta = (now - self._state_changed_at).total_seconds()
            state_age_ms = round(state_delta * 1000, 2)

        status = self._derive_status()
        normalized_instrument = self._normalize_instrument(self._instrument)
        pipeline = self._build_pipeline()

        if self._state == STATE_WAITING and market["status"] == "CLOSED":
            return {
                "status": status,
                "state": "WAITING_FOR_MARKET",
                "symbol": self._symbol,
                "instrument": normalized_instrument,
                "action": self._action,
                "probability": None,
                "confidence": None,
                "risk": "--",
                "adaptive": "--",
                "executionStatus": "--",
                "executionBadge": "MARKET CLOSED",
                "institutionalReasons": [],
                "marketStatus": "CLOSED",
                "brainScore": None,
                "scannerScore": None,
                "liquidity": "--",
                "latencyMs": None,
                "eventName": None,
                "pipeline": pipeline,
                "laston": "Waiting for live market",
                "nextScan": market.get("next_scan"),
                "signalTimestamp": None,
                "signalId": None,
                "rejectedBy": None,
                "rejectionReason": None,
                "rejectionRule": None,
                "traceId": None,
                "lastUpdated": self._last_updated.isoformat() if self._last_updated else None,
                "decisionAgeMs": decision_age_ms,
                "stateAgeMs": state_age_ms,
            }

        return {
            "status": status,
            "state": self._state,
            "symbol": self._symbol,
            "instrument": normalized_instrument,
            "action": self._action,
            "probability": self._probability,
            "confidence": self._confidence,
            "risk": self._risk_status,
            "adaptive": self._adaptive_status,
            "executionStatus": self._execution_status,
            "executionBadge": self._execution_status,
            "institutionalReasons": self._institutional_reasons,
            "marketStatus": self._market_status,
            "signalTimestamp": self._signal_timestamp,
            "signalId": self._signal_id,
            "rejectedBy": self._rejected_by,
            "rejectionReason": self._rejection_reason,
            "rejectionRule": self._rejection_rule,
            "traceId": self._trace_id,
            "brainScore": self._brain_score,
            "scannerScore": self._scanner_score,
            "liquidity": self._liquidity,
            "latencyMs": self._latency_ms,
            "eventName": self._event_name,
            "pipeline": pipeline,
            "lastUpdated": self._last_updated.isoformat() if self._last_updated else None,
            "decisionAgeMs": decision_age_ms,
            "stateAgeMs": state_age_ms,
        }

    def reset(self) -> None:
        """Reset the decision state to WAITING.

        Called on MARKET_CLOSE, POSITION_CLOSED, signal timeout, lifecycle restart.
        """
        logger.info("🔄 CurrentDecisionService reset → WAITING")
        self._set_state(STATE_WAITING)
        self._symbol = "—"
        self._instrument = None
        self._action = "WAITING"
        self._probability = None
        self._confidence = None
        self._risk_status = "--"
        self._adaptive_status = "--"
        self._execution_status = "--"
        self._institutional_reasons = []
        self._signal_timestamp = None
        self._signal_id = None
        self._market_status = "UNKNOWN"
        self._last_event_time = None
        self._last_updated = None
        self._stale = False

        self._rejected_by = None
        self._rejection_reason = None
        self._rejection_rule = None
        self._trace_id = None

        self._brain_score = None
        self._scanner_score = None
        self._liquidity = "--"
        self._latency_ms = None
        self._event_name = None
        self._pipeline = []

    def _on_probability_updated(self, payload: Any) -> None:
        """Handle PROBABILITY_UPDATED_EVENT — update probability/confidence."""
        if not isinstance(payload, dict):
            return
        prob = payload.get("probability")
        conf = payload.get("confidence")
        if prob is not None:
            self._probability = round(float(prob), 1)
        if conf is not None:
            self._confidence = round(float(conf), 1)
        instrument = payload.get("instrument")
        if isinstance(instrument, dict):
            self._instrument = instrument
        brain_score = payload.get("brain_score")
        scanner_score = payload.get("scanner_score")
        if brain_score is not None:
            self._brain_score = round(float(brain_score), 1)
        if scanner_score is not None:
            self._scanner_score = round(float(scanner_score), 1)
        self._event_name = "PROBABILITY_UPDATED_EVENT"
        self._touch()

    def _on_signal_generated(self, payload: Any) -> None:
        """Handle SIGNAL_GENERATED_EVENT."""
        if not isinstance(payload, dict):
            return

        action = payload.get("action", "NEUTRAL")
        self._symbol = payload.get("symbol", self._symbol)

        instrument = payload.get("instrument")
        if isinstance(instrument, dict):
            self._instrument = instrument

        self._signal_timestamp = payload.get("timestamp") or datetime.now(timezone.utc).isoformat()
        self._touch()

        probability = payload.get("probability")
        confidence = payload.get("confidence")
        strength = payload.get("strength")

        if probability is not None:
            self._probability = round(float(probability), 1)
        if confidence is not None:
            self._confidence = round(float(confidence), 1)
        elif strength is not None:
            self._confidence = round(float(strength) * 100, 1)

        brain_score = payload.get("brain_score")
        scanner_score = payload.get("scanner_score")
        latency_ms = payload.get("latency_ms")
        if brain_score is not None:
            self._brain_score = round(float(brain_score), 1)
        if scanner_score is not None:
            self._scanner_score = round(float(scanner_score), 1)
        if latency_ms is not None:
            try:
                self._latency_ms = round(float(latency_ms), 2)
            except (TypeError, ValueError):
                self._latency_ms = None

        self._event_name = "SIGNAL_GENERATED_EVENT"

        if isinstance(payload.get("institutional_reasons"), list):
            self._institutional_reasons = payload["institutional_reasons"]
        else:
            metadata = payload.get("metadata") or {}
            if isinstance(metadata, dict):
                reasons = []
                for key in ["pcr", "oi_buildup", "gamma", "regime", "liquidity", "feature_strength", "scanner_strength"]:
                    val = metadata.get(key)
                    if val is not None:
                        reasons.append({"label": key.replace("_", " ").title(), "passed": bool(val)})
                if reasons:
                    self._institutional_reasons = reasons

        if action in ("BUY", "SELL"):
            raw = action
            if raw == "BUY":
                self._action = "BUY_CALL"
            elif raw == "SELL":
                self._action = "BUY_PUT"
            self._set_state(STATE_SIGNAL_READY)
            logger.info("📊 CurrentDecision: SIGNAL_READY → %s %s", self._action, self._symbol)
        else:
            self._action = "WAITING"
            self._set_state(STATE_ANALYZING)
            logger.info("📊 CurrentDecision: ANALYZING (signal = %s)", action)

    def _on_risk_running(self, payload: Any) -> None:
        """Handle the start of risk evaluation."""
        self._risk_status = "RUNNING"
        self._set_state(STATE_RISK_RUNNING)
        self._touch()
        logger.info("📊 CurrentDecision: RISK_RUNNING")

    def _on_risk_approved(self, payload: Any) -> None:
        """Handle RISK_APPROVED_EVENT."""
        if not isinstance(payload, dict):
            return

        if self._state == STATE_SIGNAL_READY:
            self._risk_status = "RUNNING"
            self._set_state(STATE_RISK_RUNNING)
            self._touch()

        self._risk_status = "PASS"
        self._set_state(STATE_RISK_PASS)
        self._event_name = "RISK_APPROVED_EVENT"
        self._touch()
        logger.info("📊 CurrentDecision: RISK_PASS — %s", payload.get("symbol", self._symbol))

    def _on_risk_blocked(self, payload: Any) -> None:
        """Handle RISK_BLOCKED_EVENT."""
        if not isinstance(payload, dict):
            return

        if self._state == STATE_SIGNAL_READY:
            self._risk_status = "RUNNING"
            self._set_state(STATE_RISK_RUNNING)
            self._touch()

        self._risk_status = "FAIL"
        self._set_state(STATE_RISK_FAIL)
        self._event_name = "RISK_BLOCKED_EVENT"
        self._touch()

        rejection = payload.get("rejection") if isinstance(payload, dict) else None
        if isinstance(rejection, dict):
            self._rejected_by = rejection.get("stage", "Risk Engine")
            self._rejection_reason = rejection.get("reason", "")
            self._rejection_rule = rejection.get("rule", "")
        else:
            self._rejected_by = "Risk Engine"
            self._rejection_reason = payload.get("reason") if isinstance(payload, dict) else None

        trace_id = payload.get("trace_id") if isinstance(payload, dict) else None
        if trace_id:
            self._trace_id = trace_id

        reasons = payload.get("reasons") if isinstance(payload, dict) else None
        if reasons:
            self._institutional_reasons = [
                {"label": r, "passed": False} for r in (reasons if isinstance(reasons, list) else [str(reasons)])
            ]
        logger.info("📊 CurrentDecision: RISK_FAIL — %s | Rule: %s | Reason: %s",
                     self._symbol, self._rejection_rule, self._rejection_reason)

    def _on_liquidity_approved(self, payload: Any) -> None:
        """Handle LIQUIDITY_APPROVED_EVENT — liquidity check passed."""
        self._liquidity = "PASS"
        self._event_name = "LIQUIDITY_APPROVED_EVENT"
        self._touch()
        logger.info("📊 CurrentDecision: LIQUIDITY PASS — %s", 
                     payload.get("symbol") if isinstance(payload, dict) else self._symbol)

    def _on_liquidity_rejected(self, payload: Any) -> None:
        """Handle LIQUIDITY_REJECTED_EVENT — liquidity check failed."""
        self._liquidity = "FAIL"
        self._event_name = "LIQUIDITY_REJECTED_EVENT"
        self._touch()
        if isinstance(payload, dict):
            rejection = payload.get("rejection")
            if isinstance(rejection, dict):
                self._rejected_by = rejection.get("stage", "Liquidity Gate")
                self._rejection_reason = rejection.get("reason", "")
                self._rejection_rule = rejection.get("rule", "")
        logger.info("📊 CurrentDecision: LIQUIDITY FAIL — %s",
                     payload.get("symbol") if isinstance(payload, dict) else self._symbol)

    def _on_adaptive_pass(self, payload: Any) -> None:
        """Handle ADAPTIVE_FILTER_PASS — adaptive AI validation passed."""
        self._adaptive_status = "PASS"
        self._set_state(STATE_ADAPTIVE_PASS)
        self._event_name = "ADAPTIVE_FILTER_PASS"
        self._touch()
        logger.info("📊 CurrentDecision: ADAPTIVE PASS")

    def _on_adaptive_fail(self, payload: Any) -> None:
        """Handle ADAPTIVE_FILTER_FAIL — adaptive AI validation failed."""
        self._adaptive_status = "FAIL"
        self._set_state(STATE_ADAPTIVE_FAIL)
        self._event_name = "ADAPTIVE_FILTER_FAIL"
        self._touch()
        if isinstance(payload, dict):
            rejection = payload.get("rejection")
            if isinstance(rejection, dict):
                self._rejected_by = rejection.get("stage", "Adaptive AI")
                self._rejection_reason = rejection.get("reason", "")
                self._rejection_rule = rejection.get("rule", "")
        reasons = payload.get("reasons") if isinstance(payload, dict) else None
        if reasons:
            self._institutional_reasons = [
                {"label": r, "passed": False} for r in (reasons if isinstance(reasons, list) else [str(reasons)])
            ]
        logger.info("📊 CurrentDecision: ADAPTIVE FAIL")

    def _on_auto_trading_approved(self, payload: Any) -> None:
        """Handle AUTO_TRADING_APPROVED_EVENT — auto-trading gate passed."""
        self._adaptive_status = "PASS"
        self._set_state(STATE_AUTO_APPROVED)
        self._event_name = "AUTO_TRADING_APPROVED_EVENT"
        self._touch()
        logger.info("📊 CurrentDecision: AUTO_APPROVED")

    def _on_auto_trading_blocked(self, payload: Any) -> None:
        """Handle AUTO_TRADING_BLOCKED_EVENT — auto-trading gate blocked."""
        self._adaptive_status = "FAIL"
        self._set_state(STATE_AUTO_BLOCKED)
        self._event_name = "AUTO_TRADING_BLOCKED_EVENT"
        self._touch()
        if isinstance(payload, dict):
            rejection = payload.get("rejection")
            if isinstance(rejection, dict):
                self._rejected_by = rejection.get("stage", "Adaptive AI")
                self._rejection_reason = rejection.get("reason", "")
                self._rejection_rule = rejection.get("rule", "")
        logger.info("📊 CurrentDecision: AUTO_BLOCKED")

    def _on_capital_allocated(self, payload: Any) -> None:
        """Handle CAPITAL_ALLOCATED_EVENT — capital gate passed."""
        self._execution_status = "CAPITAL_APPROVED"
        self._event_name = "CAPITAL_ALLOCATED_EVENT"
        self._touch()
        logger.info("📊 CurrentDecision: CAPITAL APPROVED")

    def _on_capital_rejected(self, payload: Any) -> None:
        """Handle CAPITAL_REJECTED_EVENT — capital gate rejected."""
        self._adaptive_status = "FAIL"
        self._set_state(STATE_AUTO_BLOCKED)
        self._event_name = "CAPITAL_REJECTED_EVENT"
        self._touch()
        if isinstance(payload, dict):
            self._rejected_by = payload.get("rejected_by", "Capital Orchestrator")
            self._rejection_reason = payload.get("rejection_reason", "")
            self._rejection_rule = payload.get("rejection_rule", "")
            reasons = payload.get("reasons", [])
            if reasons:
                self._institutional_reasons = [
                    {"label": r, "passed": False} for r in (reasons if isinstance(reasons, list) else [str(reasons)])
                ]
        logger.info("📊 CurrentDecision: CAPITAL REJECTED")

    def _on_order_executed(self, payload: Any) -> None:
        """Handle ORDER_EXECUTED_EVENT."""
        self._execution_status = "ORDER SUBMITTED"
        self._set_state(STATE_ORDER_SUBMITTED)
        self._event_name = "ORDER_EXECUTED_EVENT"
        self._touch()
        logger.info("📊 CurrentDecision: ORDER_SUBMITTED")

    def _on_execution_created(self, payload: Any) -> None:
        """Handle EXECUTION_CREATED_EVENT — transition to position open."""
        self._execution_status = "POSITION OPEN"
        self._set_state(STATE_POSITION_OPEN)
        self._event_name = "EXECUTION_CREATED_EVENT"
        self._touch()
        logger.info("📊 CurrentDecision: POSITION_OPEN")

    def _on_position_closed(self, payload: Any) -> None:
        """Handle POSITION_CLOSED_EVENT — reset to WAITING."""
        self._execution_status = "POSITION CLOSED"
        self._set_state(STATE_POSITION_CLOSED)
        self._touch()
        logger.info("📊 CurrentDecision: POSITION_CLOSED — will reset")
        self.reset()

    def _on_market_close(self, payload: Any = None) -> None:
        """Handle MARKET_CLOSE — reset to MARKET_CLOSED."""
        self._set_state(STATE_MARKET_CLOSED)
        self._touch()
        self._market_status = "CLOSED"
        self._symbol = "—"
        self._action = None
        self._probability = None
        self._confidence = None
        self._risk_status = "--"
        self._adaptive_status = "--"
        self._execution_status = "--"
        self._execution_badge = "MARKET CLOSED"
        self._institutional_reasons = []
        self._instrument = None
        self._rejected_by = None
        self._rejection_reason = None
        self._rejection_rule = None
        self._trace_id = None
        logger.info("📊 CurrentDecision: MARKET_CLOSED — full reset")

    def _on_market_open(self, payload: Any = None) -> None:
        """Handle MARKET_OPEN — transition to SCANNING."""
        try:
            from backend_v2.layer1_market.market_status_service import market_status_service
            _feed_status = market_status_service.get_market_status().get("feed_status", "OFFLINE")
        except Exception:
            _feed_status = "OFFLINE"

        self._touch()
        self._symbol = "—"
        self._instrument = None
        self._action = None
        self._rejected_by = None
        self._rejection_reason = None
        self._rejection_rule = None
        self._trace_id = None

        if _feed_status == "LIVE":
            self._set_state(STATE_SCANNING)
            self._market_status = "LIVE"
        else:
            self._set_state(STATE_WAITING)
            self._market_status = "DEGRADED" if _feed_status == "STALE" else "OFFLINE"

        self._probability = None
        self._confidence = None
        self._risk_status = "--"
        self._adaptive_status = "--"
        self._execution_status = "--"
        self._institutional_reasons = []
        logger.info("📊 CurrentDecision: MARKET_OPEN → %s", self._state)

    def _on_scan_started(self, payload: Any) -> None:
        """Handle SCAN_STARTED — update state and timestamp."""
        self._set_state(STATE_SCANNING)
        self._touch()

    def _make_callback(self, handler: Callable[..., Any]) -> Callable[..., Any]:
        """Wrap a handler to safely call it with a payload."""
        def _cb(payload: Any = None, **kwargs: Any) -> None:
            resolved = payload if payload is not None else kwargs
            try:
                handler(resolved)
            except Exception:
                logger.exception("CurrentDecisionService handler failed")
        return _cb

    def _subscribe(self) -> None:
        """Subscribe to all relevant events already published by layer managers."""
        from backend_v2.core.bot_log_events import (
            SIGNAL_GENERATED_EVENT,
            RISK_APPROVED_EVENT,
            RISK_BLOCKED_EVENT,
            AUTO_TRADING_BLOCKED_EVENT,
            EXECUTION_CREATED_EVENT,
            ORDER_EXECUTED_EVENT,
            POSITION_CLOSED,
            MARKET_CLOSE,
            MARKET_OPEN,
            SCAN_STARTED,
            PROBABILITY_UPDATED_EVENT,
            RISK_ENGINE_INVOKED,
        )

        subscriptions: dict[str, Callable[..., Any]] = {
            SIGNAL_GENERATED_EVENT: self._make_callback(self._on_signal_generated),
            RISK_APPROVED_EVENT: self._make_callback(self._on_risk_approved),
            RISK_BLOCKED_EVENT: self._make_callback(self._on_risk_blocked),
            AUTO_TRADING_BLOCKED_EVENT: self._make_callback(self._on_auto_trading_blocked),
            EXECUTION_CREATED_EVENT: self._make_callback(self._on_execution_created),
            ORDER_EXECUTED_EVENT: self._make_callback(self._on_order_executed),
        }

        optional_events: dict[str, Callable[..., Any]] = {
            RISK_ENGINE_INVOKED: self._make_callback(self._on_risk_running),
            POSITION_CLOSED: self._make_callback(self._on_position_closed),
            MARKET_CLOSE: self._make_callback(self._on_market_close),
            MARKET_OPEN: self._make_callback(self._on_market_open),
            SCAN_STARTED: self._make_callback(self._on_scan_started),
            PROBABILITY_UPDATED_EVENT: self._make_callback(self._on_probability_updated),
        }

        try:
            from backend_v2.core.bot_log_events import (
                LIQUIDITY_APPROVED_EVENT,
                LIQUIDITY_REJECTED_EVENT,
                CAPITAL_ALLOCATED_EVENT,
                CAPITAL_REJECTED_EVENT,
            )
            optional_events[LIQUIDITY_APPROVED_EVENT] = self._make_callback(self._on_liquidity_approved)
            optional_events[LIQUIDITY_REJECTED_EVENT] = self._make_callback(self._on_liquidity_rejected)
            optional_events[CAPITAL_ALLOCATED_EVENT] = self._make_callback(self._on_capital_allocated)
            optional_events[CAPITAL_REJECTED_EVENT] = self._make_callback(self._on_capital_rejected)
        except (ImportError, AttributeError):
            logger.debug("Liquidity/capital events not available — will subscribe later if published")

        try:
            from backend_v2.core.bot_log_events import (
                ADAPTIVE_FILTER_PASS,
                ADAPTIVE_FILTER_FAIL,
                AUTO_TRADING_APPROVED_EVENT,
            )
            optional_events[ADAPTIVE_FILTER_PASS] = self._make_callback(self._on_adaptive_pass)
            optional_events[ADAPTIVE_FILTER_FAIL] = self._make_callback(self._on_adaptive_fail)
            optional_events[AUTO_TRADING_APPROVED_EVENT] = self._make_callback(self._on_auto_trading_approved)
        except (ImportError, AttributeError):
            logger.debug("Adaptive filter events not available — will subscribe later if published")

        for event_type, callback in {**subscriptions, **optional_events}.items():
            try:
                event_bus.subscribe(event_type, callback)
                self._subscriptions[event_type] = callback
                logger.debug("CurrentDecisionService subscribed to %s", event_type)
            except Exception:
                logger.debug("CurrentDecisionService could not subscribe to %s (not yet published)", event_type)

    async def _signal_expiry_loop(self) -> None:
        """Periodically check if the current signal has expired."""
        while True:
            await asyncio.sleep(30)
            if self._last_event_time is None:
                continue
            if self._state in (STATE_WAITING, STATE_MARKET_CLOSED, STATE_POSITION_CLOSED):
                continue
            elapsed = time.time() - self._last_event_time
            if elapsed > SIGNAL_TIMEOUT_SECONDS:
                logger.info("⏰ CurrentDecision signal expired after %.0f seconds — marking stale", elapsed)
                self._last_updated = datetime.now(timezone.utc)
                self._last_event_time = time.time()
                self._stale = True
                await asyncio.sleep(STALE_DISPLAY_SECONDS)
                if self._stale:
                    self.reset()

    def start(self) -> None:
        """Start the service: subscribe to events and start expiry checker."""
        if self._started:
            return
        self._subscribe()
        try:
            loop = asyncio.get_running_loop()
            loop.create_task(self._signal_expiry_loop())
        except RuntimeError:
            pass
        self._started = True
        logger.info("✅ CurrentDecisionService started — subscribed to %d event types", len(self._subscriptions))

    def stop(self) -> None:
        """Stop the service: unsubscribe all."""
        for event_type, callback in self._subscriptions.items():
            try:
                event_bus.unsubscribe(event_type, callback)
            except Exception:
                logger.debug(
                    "Failed to unsubscribe from %s",
                    event_type,
                    exc_info=True,
                )
        self._subscriptions.clear()
        self._started = False
        logger.info("✅ CurrentDecisionService stopped")

current_decision_service = CurrentDecisionService()
```

---

## 5) backend_v2/core/registry.py

```py
"""Simple service registry for backend_v2."""

from typing import Any

from .logger import get_logger


class ServiceRegistry:
    """Register and retrieve singleton-style services."""

    _instance: "ServiceRegistry | None" = None
    _shared_services: dict[str, Any] = {}

    def __new__(cls) -> "ServiceRegistry":
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self) -> None:
        self._services = self._shared_services

    def register(self, name: str, service: Any, overwrite: bool = False) -> None:
        if not overwrite and name in self._services:
            return
        if overwrite and name in self._services:
            logger = get_logger(__name__)
            old = self._services[name]
            logger.info(
                "Replacing service registration: %s old=%s new=%s",
                name,
                hex(id(old)),
                hex(id(service)),
            )
        self._services[name] = service

    def get(self, name: str, default: Any = None) -> Any:
        return self._services.get(name, default)

    def has(self, name: str) -> bool:
        return name in self._services

    def all(self) -> dict[str, Any]:
        return dict(self._services)

    def clear(self) -> None:
        """Clear all registered services from the shared registry."""
        self._services.clear()
```

---

## 6) backend_v2/core/dependency_container.py

```py
"""Minimal dependency injection container for backend_v2."""

import logging
import threading
from typing import Any, Type, TypeVar

logger = logging.getLogger(__name__)

T = TypeVar("T")


class DependencyContainer:
    """Store service instances by name for later resolution.

    Thread‑safe.  Logs duplicate registration attempts.
    """

    _instance: "DependencyContainer | None" = None
    _shared_instances: dict[str, Any] = {}

    def __new__(cls) -> "DependencyContainer":
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self) -> None:
        self._instances = self._shared_instances
        self._lock = threading.RLock()

    def register(self, name: str, instance: Any, overwrite: bool = False) -> None:
        """Register a service instance by name.

        If a service with the same name is already registered and overwrite is False,
        a warning is logged and the registration is ignored.
        """
        with self._lock:
            if not overwrite and name in self._instances:
                logger.warning(
                    "Duplicate registration attempt for service '%s' (overwrite=False).",
                    name,
                )
                return
            self._instances[name] = instance

    def resolve(self, name: str, default: Any = None) -> Any:
        """Resolve a service by name.  Returns default if not found."""
        with self._lock:
            return self._instances.get(name, default)

    def resolve_by_type(self, type_: Type[T], default: Any = None) -> Any:
        """Resolve a service by its type (instanceof check).

        This is a convenience for type‑based lookups.  It returns the first
        instance whose type matches the given type (or a subclass).
        """
        with self._lock:
            for instance in self._instances.values():
                if isinstance(instance, type_):
                    return instance
        return default

    def all(self) -> dict[str, Any]:
        """Return a copy of all registered services."""
        with self._lock:
            return dict(self._instances)

    def clear(self) -> None:
        """Clear all registered instances from the shared dependency container."""
        with self._lock:
            self._instances.clear()

    def has(self, name: str) -> bool:
        """Check if a service is registered by name."""
        with self._lock:
            return name in self._instances
```

---

## 7) backend_v2/core/event_bus.py

```py
"""In-memory event bus for backend_v2."""

import asyncio
import inspect
import os
import time
from collections import defaultdict
from typing import Any, Callable

DEBUG_EVENT_BUS = os.getenv("DEBUG_EVENT_BUS", "0") == "1"

from .logger import get_logger

logger = get_logger(__name__)


class EventBus:
    """A simple in-memory event bus to facilitate decoupled communication."""

    def __init__(self) -> None:
        self.subscribers: dict[str, list[Callable[..., Any]]] = defaultdict(list)
        self._loop: asyncio.AbstractEventLoop | None = None
        self._processed_events = 0
        self._dropped_events = 0
        self._last_published_event: str | None = None
        self._last_published_timestamp: float | None = None

    def set_loop(self, loop: asyncio.AbstractEventLoop | None) -> None:
        self._loop = loop

    def get_loop(self) -> asyncio.AbstractEventLoop | None:
        if self._loop and not self._loop.is_closed():
            return self._loop
        return None

    def clear(self) -> None:
        """Clear all subscribers and reset the configured event loop."""
        self.subscribers.clear()
        self._loop = None
        self._processed_events = 0
        self._dropped_events = 0
        self._last_published_event = None
        self._last_published_timestamp = None

    def _record_publish_attempt(self, event_type: str) -> bool:
        self._last_published_event = event_type
        self._last_published_timestamp = time.time()
        if event_type not in self.subscribers:
            self._dropped_events += 1
            return False
        self._processed_events += 1
        return True

    def publish_threadsafe(self, event_type: str, *args: Any, **kwargs: Any) -> Any:
        loop = self.get_loop()
        if loop and loop.is_running():
            return asyncio.run_coroutine_threadsafe(self.publish(event_type, *args, **kwargs), loop)
        self.publish_sync(event_type, *args, **kwargs)
        return None

    def subscribe(self, event_type: str, callback: Callable[..., Any]) -> None:
        callbacks = self.subscribers[event_type]
        if callback not in callbacks:
            callbacks.append(callback)

    def unsubscribe(self, event_type: str, callback: Callable[..., Any]) -> None:
        if event_type in self.subscribers:
            self.subscribers[event_type] = [cb for cb in self.subscribers[event_type] if cb is not callback]
            if not self.subscribers[event_type]:
                del self.subscribers[event_type]

    def publish_sync(self, event_type: str, *args: Any, **kwargs: Any) -> None:
        if not self._record_publish_attempt(event_type):
            return

        for callback in list(self.subscribers[event_type]):
            try:
                if DEBUG_EVENT_BUS:
                    print("=" * 80)
                    print("EVENT BUS")
                    print(event_type)
                    print(args)
                    print(kwargs)
                    print("=" * 80)

                result = callback(*args, **kwargs)
                if inspect.isawaitable(result):
                    try:
                        asyncio.get_running_loop()
                    except RuntimeError:
                        asyncio.run(result)
                    else:
                        asyncio.create_task(result)
            except Exception as exc:
                logger.error("Error dispatching callback for %s: %s", event_type, exc)

    async def publish(self, event_type: str, *args: Any, **kwargs: Any) -> None:
        if not self._record_publish_attempt(event_type):
            return

        for callback in list(self.subscribers[event_type]):
            try:
                if DEBUG_EVENT_BUS:
                    print("=" * 80)
                    print("EVENT BUS")
                    print(event_type)
                    print(args)
                    print(kwargs)
                    print("=" * 80)

                if asyncio.iscoroutinefunction(callback):
                    coro = callback(*args, **kwargs)
                else:
                    coro = asyncio.to_thread(callback, *args, **kwargs)
                task = asyncio.create_task(coro)
                task.add_done_callback(lambda t, name=getattr(callback, "__name__", repr(callback)): self._log_task_result(t, name))
            except Exception as exc:
                logger.error("Error scheduling callback for %s: %s", event_type, exc)

    def _log_task_result(self, task: asyncio.Task, cb_name: str) -> None:
        try:
            exc = task.exception()
            if exc:
                logger.exception("Subscriber task %s raised an exception", cb_name, exc_info=exc)
        except asyncio.CancelledError:
            pass
        except Exception:
            logger.exception("Failed while retrieving task result for %s", cb_name)

    def health_check(self) -> dict[str, Any]:
        callback_count = sum(len(v) for v in self.subscribers.values())
        return {
            "service": "event_bus",
            "status": "HEALTHY",
            "subscriber_count": callback_count,
            "callback_count": callback_count,
            "event_types": list(self.subscribers.keys()),
            "registered_events": list(self.subscribers.keys()),
            "queue_size": 0,
            "processed_events": self._processed_events,
            "dropped_events": self._dropped_events,
            "last_published_event": self._last_published_event,
            "last_published_timestamp": self._last_published_timestamp,
        }


event_bus = EventBus()
```

---

## 8) backend_v2/core/application.py

```py
"""FastAPI application factory for backend_v2 bootstrap only."""

import asyncio
import logging
import os
from contextlib import asynccontextmanager

from backend_v2.api.portfolio_router import router as portfolio_router
from backend_v2.api.bot_log_router import router as bot_log_router
from backend_v2.api.bot_log_service import bot_log_service
from backend_v2.core.current_decision_service import current_decision_service
from backend_v2.core.engine_trace import engine_trace_recorder
from backend_v2.services.dashboard_header_service import dashboard_header_service
from fastapi import FastAPI, Depends
from fastapi.middleware.cors import CORSMiddleware
from backend_v2.api.compat_router import router as compat_router
from backend_v2.api.broker_router import router as broker_router
from backend_v2.api.debug_metrics_router import router as debug_metrics_router
from backend_v2.api.debug_router import router as debug_router
from backend_v2.api.monitoring_router import router as monitoring_router
from backend_v2.api.option_chain_router import router as option_chain_router
from backend_v2.api.option_analytics_router import router as option_analytics_router
from backend_v2.api.learning_router import router as learning_router
from backend_v2.api.backtest_router import router as backtest_router
from backend_v2.api.scanner_router import router as scanner_router
from backend_v2.api.shadow_dashboard_router import router as shadow_dashboard_router
from backend_v2.api.signal_router import router as signal_router
from backend_v2.api.websocket_compat import router as websocket_compat_router
from backend_v2.api.current_decision_router import router as current_decision_router
from backend_v2.api.dashboard_router import router as dashboard_router
from backend_v2.api.routes.runtime_debug import router as runtime_debug_router
from backend_v2.api.routes.debug_inject import router as debug_inject_router
from backend_v2.api.broker_status_router import router as broker_status_router
from backend_v2.api.ai_reasoning_router import router as ai_reasoning_router

from backend_v2.core.application_lifecycle import app_lifecycle
from backend_v2.core.logger import get_logger

from .lifecycle import LifecycleManager
from .dependencies import set_dependency_container, get_event_bus, get_market_cache

logger = get_logger(__name__)
if not logging.getLogger().handlers:
    logging.basicConfig(
        level=getattr(logging, os.getenv("LOG_LEVEL", "INFO").upper(), logging.INFO),
        format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
    )


def _start_runtime_services(lifecycle_manager) -> None:
    """Start runtime services for the application without triggering scheduler lifecycle jobs."""
    service_registry = getattr(lifecycle_manager, "service_registry", None)
    if service_registry is None:
        logger.error("Cannot start runtime services: service registry is missing")
        return

    def _get_service(name: str):
        return service_registry.get(name)

    app_lifecycle.prepare_for_startup()

    def _invoke_service(name: str, method_name: str, *, required: bool = False) -> bool:
        service = _get_service(name)
        if service is None:
            message = f"Startup service not registered: {name}"
            if required:
                logger.error(message)
            else:
                logger.info(message)
            return False
        method = getattr(service, method_name, None)
        if not callable(method):
            logger.info("Startup service %s has no %s()", name, method_name)
            return False
        try:
            app_lifecycle.register(service)
            method()
            logger.info("Startup %s.%s() completed", name, method_name)
            return True
        except Exception:
            if required:
                logger.exception("Required startup service %s.%s() failed", name, method_name)
            else:
                logger.exception("Optional startup service %s.%s() failed", name, method_name)
            return False

    service_monitor = _get_service("service_monitor")
    runtime_manager = _get_service("runtime_manager")

    if runtime_manager is not None:
        app_lifecycle.register(runtime_manager)
        if hasattr(runtime_manager, "initialize"):
            runtime_manager.initialize()
            logger.info("Startup runtime_manager.initialize() completed")

    market_feed_start_invoked = _invoke_service("market_feed", "startup", required=False)
    market_feed = _get_service("market_feed")
    market_feed_running = bool(getattr(market_feed, "is_running", False)) if market_feed is not None else False
    if service_monitor is not None:
        service_monitor.update_status("Broker", "CONNECTED" if market_feed_running else "AUTH_REQUIRED")
        service_monitor.services.setdefault("Broker", {}).update(
            {"connected": market_feed_running, "startup_invoked": market_feed_start_invoked}
        )

    _invoke_service("subscription_manager", "startup", required=False)

    scheduler = _get_service("scheduler")
    if scheduler is not None:
        app_lifecycle.register(scheduler)
        try:
            from backend_v2.layer1_market.market_state import cleanup_stale_quotes
            scheduler.register_task("cleanup_stale_quotes", cleanup_stale_quotes, interval=60)
            logger.info("cleanup_stale_quotes scheduled every 60s")
        except Exception:
            logger.exception("Failed to register cleanup_stale_quotes")

    heartbeat = _get_service("heartbeat")
    if heartbeat is not None:
        app_lifecycle.register(heartbeat)

    if runtime_manager is not None and hasattr(runtime_manager, "start"):
        runtime_manager.start()
        logger.info("Startup runtime_manager.start() completed")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifecycle hook for startup and shutdown orchestration."""
    from .registry import ServiceRegistry
    from .dependency_container import DependencyContainer

    lifecycle_manager = LifecycleManager(
        service_registry=ServiceRegistry(),
        dependency_container=DependencyContainer()
    )
    app.state.lifecycle_manager = lifecycle_manager
    logger.info("Starting backend_v2 application")
    try:
        lifecycle_manager.bootstrap()

        try:
            svc_registry = lifecycle_manager.service_registry
            if svc_registry is not None:
                svc_registry.register("bot_log_service", bot_log_service)
                svc_registry.register("current_decision_service", current_decision_service)
                svc_registry.register("dashboard_header_service", dashboard_header_service)
                try:
                    from backend_v2.services.broker_status_service import broker_status_service
                    svc_registry.register("broker_status_service", broker_status_service)
                except Exception:
                    logger.debug("Optional broker_status_service import/register failed")
                try:
                    from backend_v2.services.shadow_dashboard_service import shadow_dashboard_service
                    svc_registry.register("shadow_dashboard_service", shadow_dashboard_service)
                except Exception:
                    logger.debug("Optional shadow_dashboard_service import/register failed")
        except Exception:
            logger.exception("Failed to register module-level singleton services into ServiceRegistry")

        logger.debug("Registered services after bootstrap:")
        for name in sorted(lifecycle_manager.service_registry.all().keys()):
            logger.debug("  - %s", name)

        logger.info("Initializing Layer 1 services...")
        lifecycle_manager.get_or_initialize_layer1()

        try:
            from backend_v2.layer1_market.market_state import load_last_known_quotes_from_disk
            idx_cnt, opt_cnt = load_last_known_quotes_from_disk()
            logger.info("Loaded last-known quotes from disk: %d indices, %d option quotes", idx_cnt, opt_cnt)
        except Exception:
            logger.exception("Failed to load last-known quotes from disk during startup")

        _start_runtime_services(lifecycle_manager)

        loop = asyncio.get_running_loop()
        lifecycle_manager.set_event_loop(loop)

        if lifecycle_manager.dependency_container:
            set_dependency_container(lifecycle_manager.dependency_container)

        try:
            liquidity_filter = lifecycle_manager.service_registry.get("liquidity_filter")
            if liquidity_filter is not None and hasattr(liquidity_filter, "initialize"):
                liquidity_filter.initialize()
                logger.info("LiquidityFilter initialized during lifespan")
        except Exception:
            logger.exception("Failed to initialize LiquidityFilter")

        try:
            capital_orchestrator = lifecycle_manager.service_registry.get("capital_orchestrator")
            if capital_orchestrator is not None and hasattr(capital_orchestrator, "initialize"):
                capital_orchestrator.initialize()
                logger.info("CapitalOrchestrator initialized during lifespan")
        except Exception:
            logger.exception("Failed to initialize CapitalOrchestrator")

        try:
            outcome_runtime = None
            if getattr(lifecycle_manager, "service_registry", None):
                outcome_runtime = lifecycle_manager.service_registry.get("outcome_runtime")
            if outcome_runtime is not None and hasattr(outcome_runtime, "initialize"):
                outcome_runtime.initialize()
        except Exception:
            logger.exception("Failed to initialize OutcomeRuntime")

        bot_log_service.start()
        engine_trace_recorder.start()
        current_decision_service.start()
        dashboard_header_service.start()

        yield

    finally:
        dashboard_header_service.stop()
        current_decision_service.stop()
        engine_trace_recorder.stop()
        bot_log_service.stop()
        app_lifecycle.shutdown()
        await lifecycle_manager.shutdown()
        logger.info("Shutting down backend_v2 application")


def create_app() -> FastAPI:
    """Build the FastAPI application with middleware, routes, and lifecycle hooks."""
    app = FastAPI(title="Algo Trading V2", version="1.0", lifespan=lifespan)

    app.add_middleware(
        CORSMiddleware,
        allow_origins=[
            "http://localhost:5173",
            "http://127.0.0.1:5173",
            "http://localhost",
            "http://127.0.0.1",
        ],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.get("/health")
    async def health(event_bus=Depends(get_event_bus)) -> dict:
        """Return system health including Layer 0 and Layer 1 status."""
        lifecycle_manager = getattr(app.state, "lifecycle_manager", None)
        return {
            "status": "ok",
            "event_bus": event_bus.health_check(),
            "lifecycle_manager": bool(lifecycle_manager),
        }

    return app
```

---

## 9) backend_v2/api/scanner_mapper.py

```py
from __future__ import annotations

from typing import Any


def map_scanner_status(payload: dict[str, Any] | bool | None) -> dict[str, Any]:
    if isinstance(payload, dict):
        data = payload
    else:
        data = {}
        if isinstance(payload, bool):
            data = {"running": payload, "status": "RUNNING" if payload else "STOPPED"}
    return {
        "scanner_manager_id": data.get("scanner_manager_id"),
        "running": bool(data.get("running", True)),
        "status": data.get("status", "RUNNING"),
        "candidates": data.get("candidates", []),
        "history": data.get("history", []),
        "signals": data.get("signals", []),
        "market_status": data.get("market_status", "OPEN"),
        "scanned_count": data.get("scanned_count", 0),
        "prediction_count": data.get("prediction_count", 0),
        "decision_funnel": data.get("decision_funnel") or {},
    }


def map_scanner_history(history: list[dict[str, Any]] | None) -> dict[str, Any]:
    return {"history": history or []}


def map_scanner_results(results: list[dict[str, Any]] | None) -> dict[str, Any]:
    return {"results": results or []}


def map_scanner_candidates(candidates: list[dict[str, Any]] | None) -> dict[str, Any]:
    return {"candidates": candidates or []}


def map_scanner_config(config: dict[str, Any] | None) -> dict[str, Any]:
    return {"config": config or {}}


def map_scanner_runtime(runtime: dict[str, Any] | None) -> dict[str, Any]:
    return {"runtime": runtime or {}}
```

---

## 10) backend_v2/core/contracts/scanner_candidate.py

```py
"""Scanner candidate contract for backend_v2."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(slots=True)
class ScannerCandidate:
    """Placeholder scan candidate record."""

    symbol: str
    score: float = 0.0
    metadata: dict[str, Any] = field(default_factory=dict)
    instrument: dict[str, Any] | None = None
```
