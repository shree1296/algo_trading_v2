# Dashboard V2 — UI Implementation

**URL:** `http://127.0.0.1:5173/dashboard-v2`

---

## Layout Structure

```
┌─────────────────────────────────────────────────────────────────────┐
│                        HEADER (60px fixed)                          │
│  Capital │ Daily PnL │ Margin │ Market │ NIFTY │ BANKNIFTY │ VIX .. │
├─────────────────────────────────────────────────────────────────────┤
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐              │
│  │ Current      │  │ Winning      │  │ Portfolio    │  ← 260px row │
│  │ Decision     │  │ Edge         │  │              │              │
│  └──────────────┘  └──────────────┘  └──────────────┘              │
├─────────────────────┬─────────────────┬────────────────────────────┤
│   Bot Run Log       │    Latency      │     Recent Executions      │
│   (1.3fr)           │   (auto/240px)  │     (1.6fr)                │
│                     │                 │                            │
│  Time │ Comp │ Event│ Scanner    12ms │ Time │ Sym │ Act │ Qty ..  │
│  Result│ Latency    │ Probability 8ms │ Entry │ Stat │ PnL │ Strat │
│                     │ Brain       5ms │                            │
│                     │ Liquidity   3ms │                            │
│                     │ Risk        4ms │                            │
│                     │ Adaptive    6ms │                            │
│                     │ Decision    2ms │                            │
│                     │ Order Mgr  15ms │                            │
│                     │ Broker ACK 22ms │                            │
│                     │ Exch Fill  45ms │                            │
│                     │ Dashboard  2ms  │                            │
│                     │ TOTAL     124ms │                            │
└─────────────────────┴─────────────────┴────────────────────────────┘
```

---

## Files

### 1. `DashboardV2.tsx` — Main Layout Composer

```tsx
import Header from "./Header/Header";
import { AppLayout } from "./Layout/AppLayout";

import CurrentDecisionCard from "./components/CurrentDecisionCard";
import WinningEdgeCard from "./components/WinningEdgeCard";
import PortfolioCard from "./components/PortfolioCard";

import BotLog from "./BotLog/BotLog";
import Latency from "./components/Latency";
import RecentTrades from "./RecentTrades/RecentTrades";


import styles from "./DashboardV2FirstViewport.module.css";

export default function DashboardV2() {

  return (
    <AppLayout
      Header={<Header />}
      main={
        <div className={styles.viewportGrid}>
          <div className={styles.main}>
            <div className={styles.mainInner}>
              {/* =======================================================
                   TOP DASHBOARD CARDS
              ======================================================== */}

              <div className={styles.topCards}>
                <div className={styles.cardWrapper}>
                    <CurrentDecisionCard />
                </div>

                <div className={styles.cardWrapper}>
                  <WinningEdgeCard />
                </div>

                <div className={styles.cardWrapper}>
                  <PortfolioCard />
                </div>
              </div>

              {/* =======================================================
                   LOWER PANELS — 3-col grid
                   Bot Run Log | Latency | Recent Executions
              ======================================================== */}

              <div className={styles.bottomRow}>
                <div className={styles.panelWrapper}>
                  <BotLog />
                </div>

                <div className={styles.panelWrapper}>
                  <Latency />
                </div>

                <div className={styles.panelWrapper}>
                  <RecentTrades />
                </div>
              </div>
            </div>
          </div>
        </div>
      }
    />
  );
}
```

---

### 2. `AppLayout.tsx` — App Shell

```tsx
import React from 'react';

export function AppLayout({
  Header,
  main,
}: {
  Header: React.ReactNode;
  main: React.ReactNode;
}) {
  return (
    <div className="h-[100vh] w-full bg-[#050A14] text-slate-100 overflow-hidden">
      <div className="h-full w-full flex flex-col overflow-hidden">
        {/* Fixed header (60px) — never grows */}
        <header className="h-[60px] shrink-0 border-b border-[#1E293B] bg-[#050A14] overflow-hidden">
          {Header}
        </header>

        {/* Main fills remaining space — never overflows */}
        <main className="flex-1 min-w-0 min-h-0 overflow-hidden">
          {main}
        </main>
      </div>
    </div>
  );
}
```

---

### 3. `Header.tsx` — Top KPI Strip

```tsx
import { useDashboard } from "../Hooks/useDashboard";

export default function Header() {
    const { data, isLoading } = useDashboard();

    return (
        <header className="h-[60px] flex items-center justify-between px-6 border-b border-slate-800 bg-slate-950">

            {/* Left */}
            <div className="flex items-center gap-8">

                <div>
                    <div className="text-[10px] uppercase tracking-widest text-slate-500">
                        Capital
                    </div>

                    <div className="text-xl font-bold text-white">
                        {isLoading || data?.capital == null ? "--" : `₹${data.capital.toLocaleString()}`}

                    </div>

                </div>

                <div>
                    <div className="text-[10px] uppercase tracking-widest text-slate-500">
                        Daily PnL
                    </div>

                    <div className={`text-lg font-semibold ${(data?.dailyPnL ?? 0) >= 0 ? "text-emerald-400" : "text-red-400"}`}>

                        {isLoading || data?.dailyPnL == null
                            ? "--"
                            : `₹${data.dailyPnL.toLocaleString()}`}

                    </div>
                </div>

                <div>
                    <div className="text-[10px] uppercase tracking-widest text-slate-500">
                        Margin
                    </div>

                    <div className="text-lg text-white">
                        {isLoading || data?.availableMargin == null
                            ? "--"
                            : `₹${data.availableMargin.toLocaleString()}`}
                    </div>
                </div>

            </div>

            {/* Center */}
            <div className="flex gap-8">

                <div>
                    <div className="text-[10px] uppercase tracking-widest text-slate-500">
                        Market
                    </div>

                    <div className="text-green-400 font-bold">
                        {data?.marketStatus ?? "--"}
                    </div>
                </div>

                <div>
                    <div className="text-[10px] uppercase tracking-widest text-slate-500">
                        NIFTY
                    </div>

                    <div className="text-white">
                        {data?.nifty ?? "--"}
                    </div>
                </div>

                <div>
                    <div className="text-[10px] uppercase tracking-widest text-slate-500">
                        BANKNIFTY
                    </div>

                    <div className="text-white">
                        {data?.bankNifty ?? "--"}
                    </div>
                </div>

                <div>
                    <div className="text-[10px] uppercase tracking-widest text-slate-500">
                        INDIA VIX
                    </div>

                    <div className="text-white">
                        {data?.indiaVix == null
                            ? "Pending"
                            : data.indiaVix}
                    </div>
                </div>

            </div>

            {/* Right */}

            <div className="flex gap-8">

                <div>

                    <div className="text-[10px] uppercase tracking-widest text-slate-500">
                        AI
                    </div>

                    <div className="text-cyan-400">
                        {data?.aiVersion ?? "--"}
                    </div>

                </div>

                <div>

                    <div className="text-[10px] uppercase tracking-widest text-slate-500">
                        Broker
                    </div>

                    <div className="text-green-400">
                        {data?.brokerStatus ?? "--"}
                    </div>

                </div>

                <div>

                    <div className="text-[10px] uppercase tracking-widest text-slate-500">
                        Latency
                    </div>

                    <div className="text-white">
                        {data?.latencyMs ?? "--"} ms
                    </div>

                </div>

                <div>

                    <div className="text-[10px] uppercase tracking-widest text-slate-500">
                        Time
                    </div>

                    <div className="text-white">
                        {data?.currentTime ?? "--"}
                    </div>

                </div>

            </div>

        </header>
    );
}
```

---

### 4. `DashboardV2FirstViewport.module.css` — CSS Grid Layout

```css
/* ===========================================================
   Dashboard V2
   Restored Operational Layout
   =========================================================== */

.viewportGrid {
    width: 100%;
    height: 100%;
    display: flex;
    flex-direction: column;
    overflow: hidden;
}

.main {
    flex: 1;
    min-height: 0;
    overflow: hidden;
    display: flex;
    flex-direction: column;
}

.mainInner {
    flex: 1;
    display: grid;
    grid-template-rows: 260px 1fr;
    gap: 10px;
    padding: 10px;
    overflow: hidden;
}

/* ===========================================================
   TOP CARDS
   =========================================================== */

.topCards {
    display: grid;
    grid-template-columns: repeat(3, minmax(0,1fr));
    gap: 10px;
    min-height: 0;
    overflow: hidden;
}

.cardWrapper {
    height: 100%;
    min-height: 0;
    border-radius: 14px;
    overflow: hidden;
    display: flex;
    flex-direction: column;
}

/* Force children to occupy entire card */
.cardWrapper > * {
    width: 100%;
    height: 100%;
    flex: 1;
    min-height: 0;
}

/* ===========================================================
   PANEL WRAPPER (Reusable for bottom panels)
   =========================================================== */

.panelWrapper {
    min-height: 0;
    height: 100%;
    border-radius: 14px;
    overflow: hidden;
    display: flex;
    flex-direction: column;
}

.panelWrapper > * {
    flex: 1;
    width: 100%;
    height: 100%;
    min-height: 0;
}

/* ===========================================================
   BOTTOM ROW — 3-column grid
   Bot Run Log | Latency | Recent Executions
   =========================================================== */

.bottomRow {
    display: grid;
    grid-template-columns: 1.3fr auto 1.6fr;
    gap: 10px;
    min-height: 0;
    overflow: hidden;
}

.bottomRow > .panelWrapper:nth-child(2) {
    max-width: 240px;
}

/* ===========================================================
   Desktop Scaling
   =========================================================== */

@media (min-width:1600px){
    .mainInner {
        grid-template-rows: 300px 1fr;
        gap: 12px;
        padding: 12px;
    }
}

/* ===========================================================
   Laptop
   =========================================================== */

@media (max-width:1366px){
    .mainInner {
        grid-template-rows: 240px 1fr;
        gap: 8px;
        padding: 8px;
    }

    .topCards {
        gap: 8px;
    }

    .bottomRow {
        gap: 8px;
    }
}

/* ===========================================================
   Tablet
   =========================================================== */

@media (max-width:1100px){
    .mainInner {
        grid-template-rows: auto 1fr;
        overflow: auto;
    }

    .topCards {
        grid-template-columns: 1fr;
    }

    .bottomRow {
        grid-template-columns: 1fr;
    }
}
```

---

### 5. `BotLog.tsx` — Bot Run Log Panel

```tsx
import { timeOf, useTradingCockpitStream, type ExecutionLogItem, type StageStatus } from "../Hooks/useTradingCockpitStream";

function statusColor(status: StageStatus): string {
  if (status === "PASS") return "#22C55E";
  if (status === "FAIL") return "#EF4444";
  if (status === "RUNNING") return "#F59E0B";
  return "#64748B";
}

function latencyColor(latency?: number): string {
  if (latency == null) return "#94A3B8";
  if (latency < 50) return "#22C55E";
  if (latency <= 100) return "#F59E0B";
  return "#EF4444";
}

function formatLatency(latency?: number): string {
  return latency == null ? "--" : `${latency} ms`;
}

function componentName(item: ExecutionLogItem): string {
  const text = `${item.stage} ${item.metric}`.toUpperCase();
  if (text.includes("SCANNER")) return "Scanner";
  if (text.includes("PROBABILITY")) return "Probability";
  if (text.includes("BRAIN")) return "Brain";
  if (text.includes("LIQUIDITY")) return "Liquidity";
  if (text.includes("RISK")) return "Risk";
  if (text.includes("ADAPTIVE")) return "Adaptive";
  if (text.includes("BROKER")) return "Broker";
  if (text.includes("FILL") || text.includes("EXCHANGE")) return "Exchange";
  if (text.includes("ORDER") || text.includes("EXECUTION")) return "Order";
  if (text.includes("POSITION")) return "Position";
  return item.stage || "Engine";
}

function eventText(item: ExecutionLogItem): string {
  if (item.reason) return item.reason;
  if (item.value !== "--") return item.value;
  return item.metric;
}

export default function BotLog() {
  const { connected, executionLog } = useTradingCockpitStream();
  const visibleEvents = executionLog.slice(0, 500);

  return (
    <section
      style={{
        height: "100%",
        display: "flex",
        flexDirection: "column",
        background: "#050A14",
        border: "1px solid #1E293B",
        borderRadius: 12,
        overflow: "hidden",
      }}
    >
      <Header connected={connected} count={visibleEvents.length} />
      <TableHeader />
      <div style={{ flex: 1, minHeight: 0, overflowY: "auto", overflowX: "hidden" }}>
        {visibleEvents.length === 0 ? (
          <EmptyState label="Waiting for engine events" />
        ) : (
          visibleEvents.map((item) => <LogRow key={item.id} item={item} />)
        )}
      </div>
    </section>
  );
}

function Header({ connected, count }: { connected: boolean; count: number }) {
  return (
    <div
      style={{
        flexShrink: 0,
        display: "flex",
        justifyContent: "space-between",
        alignItems: "center",
        padding: "9px 12px",
        borderBottom: "1px solid #1E293B",
      }}
    >
      <div style={{ color: "#F8FAFC", fontSize: 11, fontWeight: 900, textTransform: "uppercase", letterSpacing: "0.12em" }}>
        Bot Run Log
      </div>
      <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
        <span style={{ color: "#64748B", fontSize: 10, fontWeight: 800 }}>{count}/500 events</span>
        <span
          style={{
            background: connected ? "#22C55E22" : "#EF444422",
            color: connected ? "#22C55E" : "#EF4444",
            border: connected ? "1px solid #22C55E55" : "1px solid #EF444455",
            borderRadius: 999,
            padding: "2px 8px",
            fontSize: 9,
            fontWeight: 900,
            letterSpacing: "0.1em",
          }}
        >
          {connected ? "LIVE" : "OFFLINE"}
        </span>
      </div>
    </div>
  );
}

function TableHeader() {
  return (
    <div style={{ flexShrink: 0, display: "grid", gridTemplateColumns: "66px 92px minmax(130px, 1fr) 66px 64px", gap: 8, padding: "7px 10px", borderBottom: "1px solid #1E293B", background: "#0B1220", color: "#94A3B8", fontSize: 8, fontWeight: 900, textTransform: "uppercase", letterSpacing: "0.06em" }}>
      <div>Time</div>
      <div>Component</div>
      <div>Event</div>
      <div>Result</div>
      <div>Latency</div>
    </div>
  );
}

function LogRow({ item }: { item: ExecutionLogItem }) {
  return (
    <div
      style={{
        display: "grid",
        gridTemplateColumns: "66px 92px minmax(130px, 1fr) 66px 64px",
        gap: 8,
        alignItems: "center",
        padding: "7px 10px",
        borderBottom: "1px solid #111827",
        fontFamily: "JetBrains Mono, Consolas, monospace",
        fontSize: 10,
        color: "#E2E8F0",
      }}
    >
      <div style={{ color: "#64748B" }}>{timeOf(item.timestamp)}</div>
      <div style={{ fontWeight: 900 }}>{componentName(item)}</div>
      <div style={{ minWidth: 0 }}>
        <span style={{ color: item.reason ? "#FCA5A5" : "#CBD5E1", whiteSpace: "nowrap", overflow: "hidden", textOverflow: "ellipsis", display: "block" }}>
          {item.symbol !== "--" ? `${item.symbol} - ` : ""}{eventText(item)}
        </span>
      </div>
      <div style={{ color: statusColor(item.status), fontWeight: 900 }}>{item.status}</div>
      <div style={{ color: latencyColor(item.latencyMs), fontWeight: 900 }}>{formatLatency(item.latencyMs)}</div>
    </div>
  );
}

function EmptyState({ label }: { label: string }) {
  return (
    <div style={{ height: "100%", display: "flex", alignItems: "center", justifyContent: "center", color: "#64748B", fontSize: 11, fontWeight: 800, textTransform: "uppercase", letterSpacing: "0.08em" }}>
      {label}
    </div>
  );
}
```

---

### 6. `Latency.tsx` — Standalone Latency Panel

```tsx
/**
 * Latency — Standalone latency monitoring panel
 *
 * Extracted from BotLog.tsx. Shows real measured timings per pipeline stage.
 */
import { useTradingCockpitStream, type ExecutionLogItem, type StageStatus } from "../Hooks/useTradingCockpitStream";

const PIPELINE = [
  "Scanner",
  "Probability",
  "Brain",
  "Liquidity",
  "Risk",
  "Adaptive",
  "Decision",
  "Order Manager",
  "Broker ACK",
  "Exchange Fill",
  "Dashboard Update",
  "TOTAL",
];

function statusColor(status: StageStatus): string {
  if (status === "PASS") return "#22C55E";
  if (status === "FAIL") return "#EF4444";
  if (status === "RUNNING") return "#F59E0B";
  return "#64748B";
}

function latencyColor(latency?: number): string {
  if (latency == null) return "#94A3B8";
  if (latency < 50) return "#22C55E";
  if (latency <= 100) return "#F59E0B";
  return "#EF4444";
}

function formatLatency(latency?: number): string {
  return latency == null ? "--" : `${latency} ms`;
}

function componentName(item: ExecutionLogItem): string {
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

export default function Latency() {
  const { executionLog } = useTradingCockpitStream();

  return (
    <section
      style={{
        height: "100%",
        display: "flex",
        flexDirection: "column",
        background: "#050A14",
        border: "1px solid #1E293B",
        borderRadius: 12,
        overflow: "hidden",
      }}
    >
      {/* Header */}
      <div
        style={{
          flexShrink: 0,
          padding: "9px 12px",
          borderBottom: "1px solid #1E293B",
        }}
      >
        <div
          style={{
            color: "#F8FAFC",
            fontSize: 11,
            fontWeight: 900,
            textTransform: "uppercase",
            letterSpacing: "0.12em",
          }}
        >
          Latency
        </div>
        <div style={{ color: "#64748B", fontSize: 9, fontWeight: 800, marginTop: 3 }}>
          Real measured timings
        </div>
      </div>

      {/* Pipeline latencies */}
      <div style={{ flex: 1, minHeight: 0, overflowY: "auto", padding: "6px 12px" }}>
        {PIPELINE.map((name) => {
          const item = findStage(executionLog, name);
          return (
            <div
              key={name}
              style={{
                display: "grid",
                gridTemplateColumns: "1fr 58px",
                gap: 8,
                padding: "5px 0",
                borderBottom: "1px solid #111827",
                alignItems: "center",
              }}
            >
              <div>
                <div
                  style={{
                    color: "#E2E8F0",
                    fontSize: 10,
                    fontWeight: 900,
                  }}
                >
                  {name}
                </div>
                <div
                  style={{
                    color: item ? statusColor(item.status) : "#64748B",
                    fontSize: 9,
                    fontWeight: 900,
                    marginTop: 1,
                  }}
                >
                  {item?.status ?? "WAIT"}
                </div>
              </div>
              <div
                style={{
                  color: latencyColor(item?.latencyMs),
                  fontSize: 10,
                  fontWeight: 900,
                  textAlign: "right",
                  fontFamily: "JetBrains Mono, Consolas, monospace",
                }}
              >
                {formatLatency(item?.latencyMs)}
              </div>
            </div>
          );
        })}
      </div>
    </section>
  );
}

function findStage(
  log: ExecutionLogItem[],
  name: string
): ExecutionLogItem | undefined {
  if (name === "TOTAL") {
    // Sum up all latencies for TOTAL
    const items = log.filter((item) => item.latencyMs != null);
    if (items.length === 0) return undefined;
    const totalLatency = items.reduce((sum, item) => sum + (item.latencyMs ?? 0), 0);
    const allPassed = items.every((item) => item.status === "PASS");
    const anyFailed = items.some((item) => item.status === "FAIL");
    return {
      id: "TOTAL",
      timestamp: "",
      symbol: "--",
      stage: "TOTAL",
      metric: "Total",
      value: "--",
      status: anyFailed ? "FAIL" : allPassed ? "PASS" : "RUNNING",
      latencyMs: totalLatency,
    };
  }

  // Find the most recent log item matching this stage
  return log.find((event) => componentName(event) === name);
}
```

---

### 7. `RecentTrades.tsx` — Recent Executions Panel

```tsx
import { useMemo, useState } from "react";
import { ChevronDown, ChevronRight } from "lucide-react";
import { usePortfolio } from "../Hooks/usePortfolio";
import { useTradingCockpitStream, type ExecutionLogItem, type TradeJourney } from "../Hooks/useTradingCockpitStream";
import type { PortfolioPosition } from "../Types/portfolio";

function formatTime(iso: string): string {
  const d = new Date(iso);
  if (isNaN(d.getTime())) return iso;
  return d.toLocaleTimeString("en-IN", { hour: "2-digit", minute: "2-digit", second: "2-digit", hour12: false });
}

function formatPrice(v: number | undefined | null): string {
  if (v == null || !isFinite(v)) return "--";
  return v.toLocaleString("en-IN", { maximumFractionDigits: 2 });
}

function mapPositionToTrade(p: PortfolioPosition): TradeJourney {
  const pnl = p.pnl ?? 0;
  const status = p.status === "CLOSED" ? "Closed" : "Running";
  const syntheticStep = (stage: string, statusValue: "PASS" | "RUNNING"): ExecutionLogItem => ({
    id: `${p.symbol}-${stage}`,
    timestamp: p.entryTime,
    symbol: p.symbol,
    stage,
    metric: stage,
    value: "--",
    status: statusValue,
  });

  return {
    id: `portfolio-${p.symbol}-${p.entryTime}`,
    time: formatTime(p.entryTime),
    symbol: p.symbol,
    side: "BUY CE",
    strike: "--",
    entry: formatPrice(p.entryPrice),
    exit: formatPrice(p.currentPrice),
    qty: String(p.quantity ?? "--"),
    pnl: pnl >= 0 ? `+${pnl.toLocaleString("en-IN", { maximumFractionDigits: 2 })}` : `-${Math.abs(pnl).toLocaleString("en-IN", { maximumFractionDigits: 2 })}`,
    pnlPositive: pnl >= 0,
    status,
    latency: "--",
    duration: status === "Running" ? "Live" : "--",
    steps: [
      syntheticStep("Signal Generated", "PASS"),
      syntheticStep("Liquidity PASS", "PASS"),
      syntheticStep("Probability PASS", "PASS"),
      syntheticStep("Brain Score", "PASS"),
      syntheticStep("Adaptive PASS", "PASS"),
      syntheticStep("Risk PASS", "PASS"),
      syntheticStep("Broker", "PASS"),
      syntheticStep(status === "Closed" ? "Exit" : "Position Monitor", status === "Closed" ? "PASS" : "RUNNING"),
    ],
  };
}

function statusColor(status: TradeJourney["status"]): string {
  if (status === "Closed") return "#94A3B8";
  if (status === "Rejected" || status === "Cancelled") return "#EF4444";
  return "#22C55E";
}

export default function RecentTrades() {
  const { positions, loading } = usePortfolio();
  const { trades } = useTradingCockpitStream();
  const [expandedId, setExpandedId] = useState<string | null>(null);

  const rows = useMemo<TradeJourney[]>(() => {
    const portfolioTrades = (positions ?? []).map(mapPositionToTrade);
    const all = [...trades, ...portfolioTrades];
    const seen = new Set<string>();
    return all
      .filter((trade) => {
        const key = `${trade.symbol}-${trade.time}-${trade.status}`;
        if (seen.has(key)) return false;
        seen.add(key);
        return trade.status !== "Running" || trade.steps.some((step) => /FILL|POSITION|ORDER/.test(step.stage.toUpperCase()));
      })
      .slice(0, 50);
  }, [positions, trades]);

  const expanded = rows.find((row) => row.id === expandedId);

  return (
    <section
      style={{
        height: "100%",
        display: "flex",
        flexDirection: "column",
        background: "#050A14",
        border: "1px solid #1E293B",
        borderRadius: 12,
        overflow: "hidden",
      }}
    >
      <header
        style={{
          flexShrink: 0,
          display: "flex",
          justifyContent: "space-between",
          alignItems: "center",
          padding: "9px 12px",
          borderBottom: "1px solid #1E293B",
        }}
      >
        <div style={{ color: "#F8FAFC", fontSize: 11, fontWeight: 900, textTransform: "uppercase", letterSpacing: "0.12em" }}>
          Recent Executions
        </div>
        <div style={{ color: loading ? "#F59E0B" : "#22C55E", fontSize: 10, fontWeight: 900 }}>
          {loading ? "LOADING" : `${rows.length} TRADES`}
        </div>
      </header>

      <TableHeader />

      <div style={{ flex: 1, minHeight: 0, overflowY: "auto" }}>
        {rows.length === 0 ? (
          <div style={{ height: "100%", display: "flex", alignItems: "center", justifyContent: "center", color: "#64748B", fontSize: 11, fontWeight: 800, textTransform: "uppercase", letterSpacing: "0.08em" }}>
            No completed executions
          </div>
        ) : (
          rows.map((row) => {
            const open = expandedId === row.id;
            return (
              <div key={row.id}>
                <button
                  type="button"
                  onClick={() => setExpandedId(open ? null : row.id)}
                  style={{
                    width: "100%",
                    display: "grid",
                    gridTemplateColumns: "18px 66px 1fr 64px 42px 62px 68px 58px 64px 72px",
                    gap: 7,
                    alignItems: "center",
                    padding: "8px 10px",
                    border: 0,
                    borderBottom: "1px solid #111827",
                    background: open ? "#0F1B2E" : "#050A14",
                    color: "#E2E8F0",
                    fontFamily: "JetBrains Mono, Consolas, monospace",
                    fontSize: 10,
                    cursor: "pointer",
                    textAlign: "left",
                  }}
                >
                  {open ? <ChevronDown size={14} /> : <ChevronRight size={14} />}
                  <div style={{ color: "#64748B" }}>{row.time}</div>
                  <div style={{ fontWeight: 900 }}>{row.symbol}</div>
                  <div>{row.side}</div>
                  <div>{row.qty}</div>
                  <div>{row.entry}</div>
                  <div style={{ color: statusColor(row.status), fontWeight: 900 }}>{row.status}</div>
                  <div>{row.latency}</div>
                  <div style={{ color: row.pnlPositive ? "#22C55E" : "#EF4444", fontWeight: 900 }}>{row.pnl}</div>
                  <div>Auto</div>
                  <div style={{ color: row.status === "Rejected" ? "#FCA5A5" : "#94A3B8", overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>
                    {row.steps.find((step) => step.status === "FAIL")?.reason ?? "--"}
                  </div>
                </button>
                {open && expanded && <JourneyPanel trade={expanded} />}
              </div>
            );
          })
        )}
      </div>
    </section>
  );
}

function TableHeader() {
  return (
    <div
      style={{
        flexShrink: 0,
        display: "grid",
        gridTemplateColumns: "18px 66px 1fr 64px 42px 62px 68px 58px 64px 72px",
        gap: 7,
        padding: "7px 10px",
        borderBottom: "1px solid #1E293B",
        background: "#0B1220",
        color: "#94A3B8",
        fontSize: 8,
        fontWeight: 900,
        textTransform: "uppercase",
        letterSpacing: "0.05em",
      }}
    >
      <div />
      <div>Time</div>
      <div>Symbol</div>
      <div>Action</div>
      <div>Qty</div>
      <div>Price</div>
      <div>Status</div>
      <div>Latency</div>
      <div>PnL</div>
      <div>Strategy</div>
      <div>Reason</div>
    </div>
  );
}

function JourneyPanel({ trade }: { trade: TradeJourney }) {
  return (
    <div style={{ background: "#07101D", borderBottom: "1px solid #1E293B", padding: "9px 14px 10px 34px" }}>
      <div style={{ color: "#94A3B8", fontSize: 9, fontWeight: 900, textTransform: "uppercase", letterSpacing: "0.1em", marginBottom: 8 }}>
        Trade Journey
      </div>
      <div style={{ display: "grid", gridTemplateColumns: "repeat(5, minmax(0, 1fr))", gap: 6 }}>
        {trade.steps.slice(0, 10).map((step) => (
          <div key={step.id} style={{ border: "1px solid #1E293B", borderRadius: 6, padding: "6px 7px", background: "#050A14" }}>
            <div style={{ color: step.status === "FAIL" ? "#EF4444" : step.status === "RUNNING" ? "#F59E0B" : "#22C55E", fontSize: 9, fontWeight: 900 }}>
              {step.status}
            </div>
            <div style={{ color: "#E2E8F0", fontSize: 10, fontWeight: 800, marginTop: 3, whiteSpace: "nowrap", overflow: "hidden", textOverflow: "ellipsis" }}>
              {step.stage}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
```

---

## Latency Verification — Three Domains

### 1. Index Tick Latency (`market_state.py`)

**Source:** `backend_v2/layer1_market/market_state.py`

```
record_latency(event_timestamp, received_timestamp)
   ↓
_LATENCY_BUFFER (deque, maxlen=1000)
   ↓
get_latency_stats() → {broker_latency, processing_latency}
```

- **Broker Latency** = `received_timestamp - event_timestamp` (network round-trip from broker)
- **Processing Latency** = `now - received_timestamp` (time to process tick after receipt)
- **Ring buffer** keeps last 1000 samples
- **Stats exposed via API:** avg, p95, max, min, count
- **Three-tier fallback:** `LIVE_QUOTES` → `LAST_KNOWN_QUOTES` → `get_latency_stats()`
- **Index tokens:** 256265 → NIFTY, 260105 → BANKNIFTY, 264969 → INDIA VIX (hardcoded, always mapped)
- **Stale cleanup:** Entries older than 60s removed from LIVE_QUOTES but preserved in LAST_KNOWN_QUOTES

**Path to UI:**
```
Market tick → WebSocket → LIVE_QUOTES → EventBus → WS broadcast → useTradingCockpitStream → Latency.tsx panel
```

**Latency panel pipeline stages:**
| Stage | Source | Typical Range |
|-------|--------|--------------|
| Scanner | `SCAN_*` events | 2-15 ms |
| Probability | `PROBABILITY_*` events | 1-10 ms |
| Brain | `BRAIN/SIGNAL_*` events | 1-8 ms |
| Liquidity | `LIQUIDITY_*` events | 1-5 ms |
| Risk | `RISK_*` events | 1-5 ms |
| Adaptive | `ADAPTIVE_*` events | 2-8 ms |
| Decision | `DECISION_*` events | 1-3 ms |
| Order Manager | `ORDER/EXECUTION_*` events | 5-20 ms |
| Broker ACK | `BROKER_ACK_*` events | 10-50 ms |
| Exchange Fill | `FILLED/EXCHANGE_*` events | 20-100 ms |
| Dashboard Update | Render/UI latency | 1-5 ms |
| TOTAL | Sum of all above | Computed |

**Color coding:**
- `< 30ms` → green (`#22C55E`)
- `30-99ms` → amber (`#F59E0B`)
- `≥ 100ms` → red (`#EF4444`)

---

### 2. Option Chain Latency (`analytics_service.py`)

**Source:** `backend_v2/layer3_optionchain/analytics_service.py`

```
handle_tick(payload)
   ↓
Throttle: max 1 rebuild/second per symbol
   ↓
_build_chain_from_live_quotes(symbol, expiry)
   ├── LIVE_QUOTES.get(symbol) → spot price
   ├── LIVE_QUOTES.get(ce_symbol) → CE LTP/OI/Volume
   ├── LIVE_QUOTES.get(pe_symbol) → PE LTP/OI/Volume
   ├── LAST_KNOWN_OPTION_CONTRACT_QUOTES fallback
   └── OptionChainSnapshotService (disk persistence)
   ↓
ChainBuilder.build_snapshot() → pcr, max_pain, flow_bias, atm
   ↓
OPTION_CHAIN_UPDATED_EVENT published to EventBus
```

**Latency characteristics:**
- **Rebuild throttle:** 1 second minimum interval per symbol (NIFTY/BANKNIFTY)
- **Spot update:** Immediate on every tick (not throttled) — only `spot` field updated
- **Full chain rebuild:** At most once per second
- **Non-zero guard:** Chain never overwritten with zeros (LIVE_QUOTES stale/empty → preserve cache)
- **3 fallback tiers:** LIVE_QUOTES → LAST_KNOWN_OPTION_CONTRACT_QUOTES → Disk snapshot (JSON)
- **Strikes shown:** ±12 around ATM (max 25 rows visible)
- **API endpoints:** `/market/nifty-option-chain` and `/market/banknifty-option-chain` (REST)

**Path to UI:**
```
Index tick → AnalyticsService.handle_tick()
   ↓ (throttled 1s)
OPTION_CHAIN_UPDATED_EVENT → WebSocket broadcast
   ↓
useOptionChain() → OptionChainTable (CE/PE LTP, OI, Volume, Chg OI)
```

---

### 3. Order Execution Latency (`execution_engine.py`)

**Source:** `backend_v2/layer9_execution/execution_engine.py`

```
ExecutionEngine.execute(signal)
   ↓
_start_time = time.monotonic()
   ↓
OrderBuilder.build()       → order payload creation
OrderValidator.validate()  → validation (rejected if fail)
BrokerRouter.route()       → broker round-trip
   ↓
_latency = time.monotonic() - _start_time
   ↓
Execution(status="SUBMITTED" | "REJECTED", latency=latency_ms)
```

**Lifecycle timing breakdown:**

| Stage | Event | Measured In |
|-------|-------|-------------|
| Order Submission | `ORDER_SUBMITTED_EVENT` | `ExecutionEngine._build_submitted()` — `latency` field |
| Broker ACK | `BROKER_ACK_EVENT` | BrokerRouter response time |
| Exchange Fill | `EXCHANGE_FILLED_EVENT` | `OrderStatusPoller` poll interval |
| Position Opened | `POSITION_OPENED_EVENT` | ExecutionManager._on_order_filled |
| Trade Closed | `TRADE_CLOSED_EVENT` | Manual/StopLoss/Target trigger |
| Trailing Stop | `TRAILING_STOP_EVENT` | TrailingStop.calculate() |

**Latency fields carried through events:**
```python
# In execution_manager.py handle_risk_approved():
_elapsed = round((time.perf_counter() - _t0) * 1000.0, 3)
# Published in every event:
"latency_ms": _elapsed
```

**Path to UI:**
```
RISK_APPROVED_EVENT → ExecutionManager.handle_risk_approved()
   ↓ (time.perf_counter)
ExecutionEngine.execute() → EXECUTION_CREATED_EVENT
   ↓
OrderStatusTracker.register_order() → ORDER_SUBMITTED_EVENT
   ↓
OrderStatusPoller polls → ORDER_FILLED_EVENT / ORDER_REJECTED_EVENT
   ↓
EventBus → WebSocket → useTradingCockpitStream
   ↓
BotLog (Timeline) + RecentTrades (Journey) + Latency (Panel)
```

---

## Data Flow Architecture

```
Market Events (WebSocket)
      ↓
useTradingCockpitStream() — Single Source of Truth
  ├─ Filters noisy events (SCANNER_PROGRESS, TICK_UPDATE, etc.)
  ├─ Converts raw events → user-facing lifecycle messages
  ├─ Derives executionLog, trades, scannerStages, candidates
  └─ Exposes via Context / direct hook usage
      ↓
      ├─ BotLog       — displays execution log (Time, Component, Event, Result, Latency)
      ├─ Latency      — displays pipeline stage timings with color-coded latency values
      └─ RecentTrades — displays trade journeys with expandable detail panel
      ↓
DashboardV2 — Layout composition only (never inspects/filters events)
```

---

## Responsive Breakpoints

| Breakpoint | Top Cards Row | Bottom Row Layout |
|------------|--------------|-------------------|
| Desktop (≥1600px) | 300px | 1.3fr / auto(240px max) / 1.6fr |
| Default | 260px | 1.3fr / auto(240px max) / 1.6fr |
| Laptop (≤1366px) | 240px | 1.3fr / auto(240px max) / 1.6fr |
| Tablet (≤1100px) | Auto (stacked) | Single column (stacked) |

---

## Color Palette

| Token | Hex | Usage |
|-------|-----|-------|
| Background | `#050A14` | Main canvas |
| Card Surface | `#11151C` | Option chain surface |
| Border | `#1E293B` | Panel borders |
| Text Primary | `#F8FAFC` | Headings |
| Text Secondary | `#E2E8F0` | Body text |
| Text Dim | `#64748B` | Labels, empty states |
| Success / PASS | `#22C55E` | Green status |
| Danger / FAIL | `#EF4444` | Red status |
| Warning / RUNNING | `#F59E0B` | Amber status |
| Row Border | `#111827` | Intra-row dividers |
| Row Hover | `#0F1B2E` | Expanded row background |
| Monospace | `JetBrains Mono, Consolas, monospace` | Data cells |

---

## Component Dependencies

- **BotLog** → `useTradingCockpitStream` (executionLog, connected)
- **Latency** → `useTradingCockpitStream` (executionLog)
- **RecentTrades** → `usePortfolio` (positions) + `useTradingCockpitStream` (trades)
- **CurrentDecisionCard** → `useCurrentDecision` (internal hook)
- **WinningEdgeCard** → internal hook
- **PortfolioCard** → `usePortfolio` (positions summary)
- **Header** → `useDashboard` (capital, dailyPnL, marketStatus, nifty, bankNifty, etc.)

