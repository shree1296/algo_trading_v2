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

  // === FIX 3: Properly extract top-level scanner ===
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

  // === FIX 1: Properly extract top-level probability and win_probability ===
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

  // Build instrumentId with a comprehensive fallback chain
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

// ── Extract live market context fields from extended payload ──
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

  // === FIX 2: Properly extract top-level brain_score ===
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

// ── Lifecycle mapping for user-facing events ──────────────────────

/**
 * Maps raw internal event names to user-facing lifecycle messages.
 * Filters out noisy internal events like SCANNER_PROGRESS_EVENT,
 * TICK_UPDATE_EVENT, OPTION_CHAIN_UPDATED.
 */
function lifecycleMessage(evt: BotLogEvent): string | null {
  const event = evt.event.toUpperCase();
  const msg = evt.message.toUpperCase();

  // ── Filter out noisy internal events ──────────────────────────
  if (
    event.includes("SCANNER_PROGRESS") ||
    event.includes("TICK_UPDATE") ||
    event.includes("CANDIDATE_PROGRESS") ||
    event.includes("PROGRESS_EVENT")
  ) {
    return null;
  }

  // ── Convert raw events to user-facing messages ────────────────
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

  // Fallback: use the stageLabel for generic events
  return null;
}

function logItemFromEvent(evt: BotLogEvent, index: number): ExecutionLogItem | null {
  const label = stageLabel(evt);
  const status = statusFromEvent(evt);
  const metadata = evt.metadata || {};

  // Try to get a user-facing lifecycle message first
  const lifecycleMsg = lifecycleMessage(evt);
  if (lifecycleMsg === null) {
    // This is a filtered-out event (SCANNER_PROGRESS, TICK_UPDATE, etc.)
    return null;
  }

  const isTradingStage =
    /LIQUIDITY|OPTION|GREEK|PROBABILITY|BRAIN|ADAPTIVE|RISK|CAPITAL|POSITION SIZE|BROKER|ORDER|FILL|POSITION|EXIT|SCANNER|SCAN|CANDIDATE|TRADE|TARGET|STOP/.test(label.toUpperCase()) ||
    /RISK|ORDER|EXECUTION|POSITION|SIGNAL|PROBABILITY|AUTO_TRADING|SCAN|CANDIDATE|BROKER|FILL|TARGET|STOP|TRADE/.test(evt.event.toUpperCase());

  if (!isTradingStage) return null;

  const latencyMs = numberValue(metadata.latencyMs ?? metadata.latency_ms ?? metadata.latency);

  // Use lifecycle message as the primary display text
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

    // === FIX 4: Deduplicate candidates by instrumentId to prevent multi-row per pipeline stage ===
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

export function TradingCockpitProvider({ children }: { children: ReactNode }) {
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