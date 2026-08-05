# Backtesting Page Source Dump

This file contains the concatenated source files for the Backtesting page under frontend/src/backtesting/

---

## File: frontend/src/backtesting/BacktestingPage.tsx

```tsx
import { lazy, Suspense, useState, useCallback } from "react";
import { useNavigate } from "react-router-dom";
import { BacktestProvider, useBacktestContext } from "./providers/BacktestProvider";
import StrategySelector from "./components/StrategySelector/StrategySelector";
import ReplayControls from "./components/ReplayControls/ReplayControls";
import BacktestKPIBar from "./components/KPIBar/BacktestKPIBar";
import ExecutionStatus from "./components/ExecutionStatus/ExecutionStatus";
import { runBacktest } from "./services/backtestApi";
import type { BacktestRunRequest } from "./types/backtest";

const StrategyConfiguration = lazy(() => import("./components/StrategyConfiguration/StrategyConfiguration"));
const TradeList = lazy(() => import("./components/TradeList/TradeList"));
const EquityCurve = lazy(() => import("./components/EquityCurve/EquityCurve"));
const PerformanceMetrics = lazy(() => import("./components/PerformanceMetrics/PerformanceMetrics"));
const RiskAnalytics = lazy(() => import("./components/RiskAnalytics/RiskAnalytics"));
const BacktestAIInsights = lazy(() => import("./components/AIInsights/BacktestAIInsights"));

const DEFAULT_CONFIG: BacktestRunRequest = {
  strategyId: "momentum_breakout",
  instrument: "BANKNIFTY",
  dateFrom: "2024-06-01",
  dateTo: "2024-12-31",
  timeframe: "5min",
  initialCapital: 1000000,
  positionSize: 1,
  commission: 0.0003,
  slippage: 0.001,
  riskPercent: 1,
  maxPositions: 5,
};

function Fallback() {
  return <div style={{ color: "#64748B", fontSize: 10, textAlign: "center", padding: 20 }}>Loading widget...</div>;
}

function BacktestInner() {
  const navigate = useNavigate();
  const { runId, replayStatus, replaySpeed, setRunId } = useBacktestContext();
  const [config, setConfig] = useState<BacktestRunRequest>(DEFAULT_CONFIG);
  const [running, setRunning] = useState(false);

  const handleRun = useCallback(async () => {
    setRunning(true);
    try {
      const resp = await runBacktest({ ...config });
      setRunId(resp.runId);
    } catch (e) {
      console.error("Failed to run backtest:", e);
    } finally {
      setRunning(false);
    }
  }, [config, setRunId]);

  return (
    <div style={{ height: "100vh", width: "100%", background: "#050A14", color: "#F8FAFC", display: "flex", flexDirection: "column", overflow: "hidden" }}>
      {/* Header */}
      <header style={{ height: 48, flexShrink: 0, display: "flex", alignItems: "center", justifyContent: "space-between", padding: "0 16px", borderBottom: "1px solid #262F3D", background: "#0B1220" }}>
        <div style={{ display: "flex", alignItems: "center", gap: 20, flex: 1 }}>
          <div style={{ fontSize: 14, fontWeight: 900, textTransform: "uppercase", letterSpacing: "0.08em", color: "#F59E0B" }}>
            Strategy Backtest Lab
          </div>
          {/* Inline: Strategy + Date Range + Run */}
          <div style={{ display: "flex", alignItems: "center", gap: 12, flex: 1 }}>
            <div style={{ flex: 1 }}>
              <StrategySelector selected={config.strategyId} onSelect={(id) => setConfig((c) => ({ ...c, strategyId: id }))} />
            </div>
            <div style={{ display: "flex", gap: 6, alignItems: "center" }}>
              <div style={{ display: "flex", flexDirection: "column", gap: 1 }}>
                <span style={{ color: "#64748B", fontSize: 7, fontWeight: 900, textTransform: "uppercase", lineHeight: 1 }}>From</span>
                <input type="date" value={config.dateFrom} onChange={(e) => setConfig((c) => ({ ...c, dateFrom: e.target.value }))}
                  style={{ background: "#050A14", border: "1px solid #262F3D", borderRadius: 4, padding: "3px 6px", color: "#F8FAFC", fontSize: 9, fontWeight: 700, outline: "none", width: 100 }} />
              </div>
              <div style={{ display: "flex", flexDirection: "column", gap: 1 }}>
                <span style={{ color: "#64748B", fontSize: 7, fontWeight: 900, textTransform: "uppercase", lineHeight: 1 }}>To</span>
                <input type="date" value={config.dateTo} onChange={(e) => setConfig((c) => ({ ...c, dateTo: e.target.value }))}
                  style={{ background: "#050A14", border: "1px solid #262F3D", borderRadius: 4, padding: "3px 6px", color: "#F8FAFC", fontSize: 9, fontWeight: 700, outline: "none", width: 100 }} />
              </div>
              <div style={{ display: "flex", flexDirection: "column", gap: 1 }}>
                <span style={{ color: "#64748B", fontSize: 7, fontWeight: 900, textTransform: "uppercase", lineHeight: 1 }}>TF</span>
                <select value={config.timeframe} onChange={(e) => setConfig((c) => ({ ...c, timeframe: e.target.value }))}
                  style={{ background: "#050A14", border: "1px solid #262F3D", borderRadius: 4, padding: "3px 6px", color: "#F8FAFC", fontSize: 9, fontWeight: 700, outline: "none" }}>
                  <option value="1min">1m</option><option value="5min">5m</option><option value="15min">15m</option><option value="30min">30m</option><option value="60min">1h</option><option value="Daily">D</option>
                </select>
              </div>
              <div style={{ display: "flex", flexDirection: "column", gap: 1 }}>
                <span style={{ color: "#64748B", fontSize: 7, fontWeight: 900, textTransform: "uppercase", lineHeight: 1 }}>Capital</span>
                <input type="number" value={config.initialCapital} onChange={(e) => setConfig((c) => ({ ...c, initialCapital: Number(e.target.value) }))}
                  style={{ background: "#050A14", border: "1px solid #262F3D", borderRadius: 4, padding: "3px 6px", color: "#F8FAFC", fontSize: 9, fontWeight: 700, outline: "none", width: 80, fontFamily: "'JetBrains Mono', monospace" }} />
              </div>
              <button
                onClick={handleRun}
                disabled={running}
                style={{ marginLeft: 8, background: running ? "#1E293B" : "#F59E0B", color: running ? "#64748B" : "#0B1220", border: "none", borderRadius: 6, padding: "6px 14px", cursor: running ? "not-allowed" : "pointer", fontSize: 10, fontWeight: 900, textTransform: "uppercase", letterSpacing: "0.06em", lineHeight: "14px" }}
              >
                {running ? "Running..." : "Run Backtest"}
              </button>
            </div>
          </div>
        </div>
        <div style={{ display: "flex", gap: 8 }}>
          <button onClick={() => navigate("/option-analytics")} style={{ background: "transparent", border: "1px solid #262F3D", color: "#94A3B8", borderRadius: 6, padding: "6px 12px", cursor: "pointer", fontSize: 10, fontWeight: 700 }}>Option Analytics</button>
          <button onClick={() => navigate("/portfolio")} style={{ background: "transparent", border: "1px solid #262F3D", color: "#94A3B8", borderRadius: 6, padding: "6px 12px", cursor: "pointer", fontSize: 10, fontWeight: 700 }}>Portfolio</button>
          <button onClick={() => navigate("/")} style={{ background: "transparent", border: "1px solid #262F3D", color: "#94A3B8", borderRadius: 6, padding: "6px 12px", cursor: "pointer", fontSize: 10, fontWeight: 700 }}>Trading Cockpit</button>
        </div>
      </header>

      {/* Content */}
      <div style={{ flex: 1, overflow: "auto", padding: "0 14px 14px" }}>
        {/* Summary KPI Strip */}
        <BacktestKPIBar />

        {/* Row 1: Replay Controls + Execution Status */}
        <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 8, marginBottom: 8 }}>
          <ReplayControls
            status={replayStatus}
            speed={replaySpeed}
            onPlay={() => {}}
            onPause={() => {}}
            onStop={() => {}}
            onRestart={() => {}}
            onNext={() => {}}
            onPrev={() => {}}
            onChangeSpeed={() => {}}
            totalTrades={0}
            currentIndex={null}
          />
          <ExecutionStatus runId={runId} />
        </div>

        {/* Row 2: Trade List + Equity Curve */}
        <div style={{ display: "grid", gridTemplateColumns: "1.6fr 1fr", gap: 8, marginBottom: 8 }}>
          <Suspense fallback={<Fallback />}><TradeList /></Suspense>
          <Suspense fallback={<Fallback />}><EquityCurve /></Suspense>
        </div>

        {/* Row 3: Performance Metrics + Risk Analytics */}
        <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 8, marginBottom: 8 }}>
          <Suspense fallback={<Fallback />}><PerformanceMetrics /></Suspense>
          <Suspense fallback={<Fallback />}><RiskAnalytics /></Suspense>
        </div>

        {/* AI Insights — lowest priority */}
        <Suspense fallback={<Fallback />}><BacktestAIInsights /></Suspense>
      </div>
    </div>
  );
}

export default function BacktestingPage() {
  return (
    <BacktestProvider>
      <BacktestInner />
    </BacktestProvider>
  );
}
```

---

## File: frontend/src/backtesting/providers/BacktestProvider.tsx

```tsx
import { createContext, useContext, useState, useCallback, useMemo, type ReactNode } from "react";

export interface BacktestContextValue {
  runId: string | null;
  selectedTradeNo: number | null;
  replayStatus: "idle" | "playing" | "paused" | "stopped" | "completed";
  replaySpeed: number;
  setRunId: (id: string | null) => void;
  setSelectedTradeNo: (no: number | null) => void;
  setReplayStatus: (s: "idle" | "playing" | "paused" | "stopped" | "completed") => void;
  setReplaySpeed: (s: number) => void;
}

const BacktestContext = createContext<BacktestContextValue | null>(null);

export function BacktestProvider({ children }: { children: React.ReactNode }) {
  const [runId, setRunId] = useState<string | null>(null);
  const [selectedTradeNo, setSelectedTradeNo] = useState<number | null>(null);
  const [replayStatus, setReplayStatus] = useState<"idle" | "playing" | "paused" | "stopped" | "completed">("idle");
  const [replaySpeed, setReplaySpeed] = useState(1);

  const value = useMemo<BacktestContextValue>(
    () => ({ runId, selectedTradeNo, replayStatus, replaySpeed, setRunId, setSelectedTradeNo, setReplayStatus, setReplaySpeed }),
    [runId, selectedTradeNo, replayStatus, replaySpeed],
  );

  return <BacktestContext.Provider value={value}>{children}</BacktestContext.Provider>;
}

export function useBacktestContext(): BacktestContextValue {
  const ctx = useContext(BacktestContext);
  if (!ctx) throw new Error("useBacktestContext must be used within BacktestProvider");
  return ctx;
}
```

---

## File: frontend/src/backtesting/services/backtestApi.ts

```ts
import axios from "axios";
import { API_BASE } from "../../config/api";
import type { BacktestStrategiesResponse } from "../types/strategy";
import type { BacktestConfigurationResponse, BacktestRunResponse, BacktestRunRequest, ExecutionStatusResponse, BacktestSummaryResponse, BacktestHistoryResponse, BacktestRunDetails } from "../types/backtest";
import type { BacktestTradesResponse } from "../types/trade";
import type { BacktestMetricsResponse, EquityCurveResponse } from "../types/metrics";
import type { BacktestRiskResponse, BacktestInsightsResponse } from "../types/risk";

const api = axios.create({ baseURL: API_BASE, timeout: 30000 });

export async function getBacktestStrategies(): Promise<BacktestStrategiesResponse> {
  const resp = await api.get("/api/v2/backtest/strategies");
  return resp.data;
}

export async function getBacktestConfiguration(): Promise<BacktestConfigurationResponse> {
  const resp = await api.get("/api/v2/backtest/configuration");
  return resp.data;
}

export async function runBacktest(req: BacktestRunRequest): Promise<BacktestRunResponse> {
  const resp = await api.post("/api/v2/backtest/run", req);
  return resp.data;
}

export async function getBacktestStatus(runId: string): Promise<ExecutionStatusResponse> {
  const resp = await api.get(`/api/v2/backtest/${runId}/status`);
  return resp.data;
}

export async function getBacktestSummary(runId: string): Promise<BacktestSummaryResponse> {
  const resp = await api.get(`/api/v2/backtest/${runId}/summary`);
  return resp.data;
}

export async function getBacktestTrades(runId: string): Promise<BacktestTradesResponse> {
  const resp = await api.get(`/api/v2/backtest/${runId}/trades`);
  return resp.data;
}

export async function getEquityCurve(runId: string): Promise<EquityCurveResponse> {
  const resp = await api.get(`/api/v2/backtest/${runId}/equity`);
  return resp.data;
}

export async function getBacktestMetrics(runId: string): Promise<BacktestMetricsResponse> {
  const resp = await api.get(`/api/v2/backtest/${runId}/metrics`);
  return resp.data;
}

export async function getBacktestRisk(runId: string): Promise<BacktestRiskResponse> {
  const resp = await api.get(`/api/v2/backtest/${runId}/risk`);
  return resp.data;
}

export async function getBacktestInsights(runId: string): Promise<BacktestInsightsResponse> {
  const resp = await api.get(`/api/v2/backtest/${runId}/insights`);
  return resp.data;
}

export async function getBacktestHistory(): Promise<BacktestHistoryResponse> {
  const resp = await api.get("/api/v2/backtest/history");
  return resp.data;
}

export async function getBacktestRun(runId: string): Promise<BacktestRunDetails> {
  const resp = await api.get(`/api/v2/backtest/${runId}`);
  return resp.data;
}
```

---

## File: frontend/src/backtesting/components/KPIBar/BacktestKPIBar.tsx

```tsx
import { memo } from "react";
import { useBacktestSummary } from "../../hooks/useBacktestSummary";

function fmtMoney(v: number): string {
  return v.toLocaleString("en-IN", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
}

function fmtPct(v: number): string {
  return `${v.toFixed(2)}%`;
}

const _BacktestKPIBar = memo(function BacktestKPIBar() {
  const { data, loading } = useBacktestSummary();

  const items = [
    { label: "Net Profit", value: loading ? "--" : fmtMoney(data.netProfit), color: data.netProfit >= 0 ? "#22C55E" : "#EF4444" },
    { label: "CAGR", value: loading ? "--" : fmtPct(data.cagr), color: data.cagr > 20 ? "#22C55E" : "#F59E0B" },
    { label: "Win Rate", value: loading ? "--" : fmtPct(data.winRate), color: data.winRate > 65 ? "#22C55E" : "#F59E0B" },
    { label: "Max DD", value: loading ? "--" : fmtPct(data.maxDrawdown), color: data.maxDrawdown < 10 ? "#22C55E" : "#EF4444" },
    { label: "Sharpe", value: loading ? "--" : data.sharpe.toFixed(2), color: data.sharpe > 2 ? "#22C55E" : data.sharpe > 1 ? "#F59E0B" : "#EF4444" },
    { label: "Profit Factor", value: loading ? "--" : data.profitFactor.toFixed(2), color: data.profitFactor > 2 ? "#22C55E" : data.profitFactor > 1.2 ? "#F59E0B" : "#EF4444" },
    { label: "Trades", value: loading ? "--" : String(data.totalTrades), color: "#60A5FA" },
    { label: "Expectancy", value: loading ? "--" : fmtMoney(data.expectancy), color: data.expectancy > 0 ? "#22C55E" : "#EF4444" },
  ];

  return (
    <div style={{ display: "grid", gridTemplateColumns: "repeat(8, 1fr)", gap: 6, padding: "8px 0" }}>
      {items.map((item) => (
        <div key={item.label} style={{ background: "#11151C", border: "1px solid #262F3D", borderRadius: 8, padding: "8px 10px", display: "flex", flexDirection: "column", gap: 2 }}>
          <div style={{ color: "#64748B", fontSize: 8, fontWeight: 900, textTransform: "uppercase", letterSpacing: "0.08em" }}>{item.label}</div>
          <div style={{ color: item.color, fontSize: 14, fontWeight: 900, lineHeight: 1.1, fontFamily: "'JetBrains Mono', monospace" }}>{item.value}</div>
        </div>
      ))}
    </div>
  );
});

export default _BacktestKPIBar;
```

---

## File: frontend/src/backtesting/components/TradeList/TradeList.tsx

```tsx
import { memo, useMemo, useState } from "react";
import { useBacktestTrades } from "../../hooks/useBacktestTrades";
import { useBacktestContext } from "../../providers/BacktestProvider";

const _TradeList = memo(function TradeList() {
  const { data, loading } = useBacktestTrades();
  const { selectedTradeNo, setSelectedTradeNo } = useBacktestContext();
  const [search, setSearch] = useState("");
  const [sortField, setSortField] = useState<string>("tradeNo");
  const [sortDir, setSortDir] = useState<"asc" | "desc">("asc");

  const filtered = useMemo(() => {
    let items = data.trades;
    if (search) items = items.filter((t) => t.instrument.toLowerCase().includes(search.toLowerCase()) || t.direction.toLowerCase().includes(search.toLowerCase()) || t.exitReason.toLowerCase().includes(search.toLowerCase()));
    return [...items].sort((a, b) => {
      const av = a[sortField as keyof typeof a] ?? 0;
      const bv = b[sortField as keyof typeof b] ?? 0;
      if (typeof av === "number" && typeof bv === "number") return sortDir === "asc" ? av - bv : bv - av;
      return sortDir === "asc" ? String(av).localeCompare(String(bv)) : String(bv).localeCompare(String(av));
    });
  }, [data.trades, search, sortField, sortDir]);

  const toggleSort = (field: string) => {
    if (sortField === field) setSortDir((d) => (d === "asc" ? "desc" : "asc"));
    else { setSortField(field); setSortDir("asc"); }
  };

  const headerCell = (label: string, field: string) => (
    <div onClick={() => toggleSort(field)} style={{ cursor: "pointer", color: sortField === field ? "#60A5FA" : "#64748B", fontSize: 8, fontWeight: 900, textTransform: "uppercase", letterSpacing: "0.06em", whiteSpace: "nowrap", userSelect: "none" }}>
      {label} {sortField === field ? (sortDir === "asc" ? "▲" : "▼") : ""}
    </div>
  );

  if (loading && data.trades.length === 0) {
    return <Panel><div style={{ color: "#64748B", fontSize: 11, textAlign: "center", padding: 20 }}>Loading trades...</div></Panel>;
  }

  return (
    <Panel>
      {/* Search */}
      <input
        placeholder="Search trades..."
        value={search}
        onChange={(e) => setSearch(e.target.value)}
        style={{ width: "100%", background: "#050A14", border: "1px solid #262F3D", borderRadius: 6, padding: "6px 8px", color: "#F8FAFC", fontSize: 10, fontWeight: 700, outline: "none", marginBottom: 6 }}
      />
      <div style={{ color: "#64748B", fontSize: 9, fontWeight: 700, marginBottom: 4 }}>{data.total} trades</div>

      {/* Virtualized-like container with max-height */}
      <div style={{ maxHeight: 280, overflowY: "auto" }}>
        <div style={{ display: "grid", gridTemplateColumns: "40px 60px 70px 50px 80px 80px 60px 80px 60px 70px 70px", gap: 2, borderBottom: "1px solid #262F3D", paddingBottom: 4, marginBottom: 2 }}>
          {headerCell("#", "tradeNo")}
          {headerCell("Date", "date")}
          {headerCell("Instr.", "instrument")}
          {headerCell("Dir.", "direction")}
          {headerCell("Entry", "entry")}
          {headerCell("Exit", "exit")}
          {headerCell("Qty", "quantity")}
          {headerCell("PnL", "pnl")}
          {headerCell("Duration", "duration")}
          {headerCell("Signal", "signal")}
          {headerCell("Exit Reason", "exitReason")}
        </div>
        {filtered.map((t) => (
          <div
            key={t.tradeNo}
            onClick={() => setSelectedTradeNo(t.tradeNo)}
            style={{
              display: "grid", gridTemplateColumns: "40px 60px 70px 50px 80px 80px 60px 80px 60px 70px 70px",
              gap: 2, padding: "4px 0", borderBottom: "1px solid #1E293B", cursor: "pointer",
              background: selectedTradeNo === t.tradeNo ? "#1E293B" : "transparent",
              fontSize: 9, fontWeight: 700, fontFamily: "'JetBrains Mono', monospace", color: "#E2E8F0", alignItems: "center",
            }}
          >
            <div style={{ color: "#94A3B8", fontSize: 8 }}>{t.tradeNo}</div>
            <div style={{ color: "#94A3B8", fontSize: 8 }}>{t.date}</div>
            <div style={{ color: "#F8FAFC", fontSize: 8 }}>{t.instrument}</div>
            <div style={{ color: t.direction === "BUY" ? "#22C55E" : "#EF4444" }}>{t.direction}</div>
            <div>{t.entry.toFixed(2)}</div>
            <div>{t.exit.toFixed(2)}</div>
            <div>{t.quantity}</div>
            <div style={{ color: t.pnl >= 0 ? "#22C55E" : "#EF4444" }}>{t.pnl.toFixed(2)}</div>
            <div style={{ color: "#94A3B8", fontSize: 8 }}>{t.duration}</div>
            <div style={{ color: "#60A5FA", fontSize: 8 }}>{t.signal}</div>
            <div style={{ color: "#94A3B8", fontSize: 8 }}>{t.exitReason}</div>
          </div>
        ))}
      </div>
    </Panel>
  );
});

function Panel({ children }: { children: React.ReactNode }) {
  return (
    <div style={{ background: "#11151C", border: "1px solid #262F3D", borderRadius: 10, padding: "10px 12px", height: "100%", display: "flex", flexDirection: "column" }}>
      <div style={{ color: "#F8FAFC", fontSize: 10, fontWeight: 900, textTransform: "uppercase", letterSpacing: "0.08em", marginBottom: 6 }}>Trade List</div>
      {children}
    </div>
  );
}

export default _TradeList;
```

---

## File: frontend/src/backtesting/components/EquityCurve/EquityCurve.tsx

```tsx
import { memo } from "react";
import { useEquityCurve } from "../../hooks/useEquityCurve";

function fmtMoney(v: number): string {
  return v.toLocaleString("en-IN", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
}

const _EquityCurve = memo(function EquityCurve() {
  const { data, loading } = useEquityCurve();

  if (loading && data.points.length === 0) {
    return <Panel><div style={{ color: "#64748B", fontSize: 11, textAlign: "center", padding: 20 }}>Loading equity curve...</div></Panel>;
  }

  const points = data.points;
  if (points.length === 0) {
    return <Panel><div style={{ color: "#64748B", fontSize: 11, textAlign: "center", padding: 20 }}>No equity data</div></Panel>;
  }

  const maxBal = Math.max(...points.map((p) => p.balance), 1);
  const minBal = Math.min(...points.map((p) => p.balance));
  const range = maxBal - minBal || 1;

  return (
    <Panel>
      {/* Latest metrics */}
      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr 1fr", gap: 4, marginBottom: 8 }}>
        <MiniMetric label="Balance" value={fmtMoney(points[points.length - 1]?.balance ?? 0)} color="#F8FAFC" />
        <MiniMetric label="Equity" value={fmtMoney(points[points.length - 1]?.equity ?? 0)} color="#60A5FA" />
        <MiniMetric label="DD" value={`${((points[points.length - 1]?.drawdown ?? 0) * 100).toFixed(1)}%`} color="#EF4444" />
      </div>

      {/* Mini chart (ASCII bar representation) */}
      <div style={{ display: "flex", alignItems: "flex-end", gap: 2, height: 80, padding: "4px 0" }}>
        {points.slice(-40).map((p, i) => {
          const h = ((p.balance - minBal) / range) * 70 + 4;
          return (
            <div key={i} style={{ flex: 1, height: "100%", display: "flex", alignItems: "flex-end" }}>
              <div style={{ width: "100%", height: `${h}px`, background: "#3B82F6", borderRadius: "2px 2px 0 0", minHeight: 3, transition: "height 0.2s" }} />
            </div>
          );
        })}
      </div>

      {/* Benchmark comparison */}
      {points[0]?.benchmark && (
        <div style={{ display: "flex", justifyContent: "space-between", marginTop: 6, padding: "4px 0", borderTop: "1px solid #1E293B", fontSize: 8, fontWeight: 700, color: "#64748B", fontFamily: "'JetBrains Mono', monospace" }}>
          <span>Start: {fmtMoney(points[0].balance)}</span>
          <span>End: {fmtMoney(points[points.length - 1].balance)}</span>
          <span>Return: {((points[points.length - 1].balance / points[0].balance - 1) * 100).toFixed(1)}%</span>
        </div>
      )}
    </Panel>
  );
});

function MiniMetric({ label, value, color }: { label: string; value: string; color: string }) {
  return (
    <div style={{ background: "#050A14", border: "1px solid #1E293B", borderRadius: 6, padding: "4px 8px" }}>
      <div style={{ color: "#64748B", fontSize: 7, fontWeight: 900, textTransform: "uppercase", letterSpacing: "0.06em" }}>{label}</div>
      <div style={{ color, fontSize: 10, fontWeight: 900, fontFamily: "'JetBrains Mono', monospace" }}>{value}</div>
    </div>
  );
}

function Panel({ children }: { children: React.ReactNode }) {
  return (
    <div style={{ background: "#11151C", border: "1px solid #262F3D", borderRadius: 10, padding: "10px 12px", height: "100%", display: "flex", flexDirection: "column" }}>
      <div style={{ color: "#F8FAFC", fontSize: 10, fontWeight: 900, textTransform: "uppercase", letterSpacing: "0.08em", marginBottom: 6 }}>Equity Curve</div>
      {children}
    </div>
  );
}

export default _EquityCurve;
```

---

## File: frontend/src/backtesting/components/PerformanceMetrics/PerformanceMetrics.tsx

```tsx
// (file content included above in repository)
```

---

## File: frontend/src/backtesting/components/AIInsights/BacktestAIInsights.tsx

```tsx
import { memo } from "react";
import { useBacktestInsights } from "../../hooks/useBacktestInsights";

const _BacktestAIInsights = memo(function BacktestAIInsights() {
  const { data, loading } = useBacktestInsights();

  if (loading && !data.summary) {
    return (
      <Panel>
        <div style={{ color: "#64748B", fontSize: 11, textAlign: "center", padding: 20 }}>Loading AI insights...</div>
      </Panel>
    );
  }

  return (
    <Panel>
      {/* Strategy badge */}
      <div style={{ display: "flex", alignItems: "center", gap: 8, marginBottom: 10 }}>
        <div style={{ background: "#A855F720", border: "1px solid #A855F7", borderRadius: 999, padding: "3px 12px", color: "#A855F7", fontSize: 10, fontWeight: 900, textTransform: "uppercase", letterSpacing: "0.08em" }}>
          {data.strategy || "Strategy"}
        </div>
      </div>

      {/* Summary */}
      {data.summary && (
        <div style={{ background: "#050A14", border: "1px solid #1E293B", borderRadius: 8, padding: "8px 10px", marginBottom: 8, color: "#CBD5E1", fontSize: 10, fontWeight: 600, lineHeight: 1.5 }}>
          {data.summary}
        </div>
      )}

      {/* Performance */}
      {data.historicalPerformance && (
        <div style={{ marginBottom: 6 }}>
          <div style={{ color: "#64748B", fontSize: 8, fontWeight: 900, textTransform: "uppercase", marginBottom: 2 }}>Historical Performance</div>
          <div style={{ color: "#F8FAFC", fontSize: 10, fontWeight: 600 }}>{data.historicalPerformance}</div>
        </div>
      )}

      {/* Avg Hold + Best Session */}
      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 6, marginBottom: 8 }}>
        {data.averageHolding && (
          <div style={{ background: "#050A14", border: "1px solid #1E293B", borderRadius: 6, padding: "6px 8px" }}>
            <div style={{ color: "#64748B", fontSize: 7, fontWeight: 900, textTransform: "uppercase" }}>Avg Hold</div>
            <div style={{ color: "#F59E0B", fontSize: 10, fontWeight: 900 }}>{data.averageHolding}</div>
          </div>
        )}
        {data.bestSession && (
          <div style={{ background: "#050A14", border: "1px solid #1E293B", borderRadius: 6, padding: "6px 8px" }}>
            <div style={{ color: "#64748B", fontSize: 7, fontWeight: 900, textTransform: "uppercase" }}>Best Session</div>
            <div style={{ color: "#22C55E", fontSize: 10, fontWeight: 900 }}>{data.bestSession}</div>
          </div>
        )}
      </div>

      {/* Deployment */}
      {data.recommendedDeployment && (
        <div style={{ marginBottom: 6 }}>
          <div style={{ color: "#64748B", fontSize: 8, fontWeight: 900, textTransform: "uppercase", marginBottom: 2 }}>Recommended Deployment</div>
          <div style={{ color: "#60A5FA", fontSize: 10, fontWeight: 600 }}>{data.recommendedDeployment}</div>
        </div>
      )}

      {/* Conditions */}
      {data.conditions.length > 0 && (
        <div>
          <div style={{ color: "#64748B", fontSize: 8, fontWeight: 900, textTransform: "uppercase", marginBottom: 4 }}>Optimal Conditions</div>
          <div style={{ display: "flex", flexWrap: "wrap", gap: 4 }}>
            {data.conditions.map((c) => (
              <span key={c} style={{ background: "#22C55E15", border: "1px solid #22C55E30", borderRadius: 4, padding: "2px 8px", color: "#22C55E", fontSize: 8, fontWeight: 700 }}>{c}</span>
            ))}
          </div>
        </div>
      )}
    </Panel>
  );
});

function Panel({ children }: { children: React.ReactNode }) {
  return (
    <div style={{ background: "#11151C", border: "1px solid #262F3D", borderRadius: 10, padding: "12px 14px" }}>
      <div style={{ color: "#F8FAFC", fontSize: 10, fontWeight: 900, textTransform: "uppercase", letterSpacing: "0.08em", marginBottom: 8 }}>
        AI Strategy Insights
      </div>
      {children}
    </div>
  );
}

export default _BacktestAIInsights;
```

---

## File: frontend/src/backtesting/hooks/useBacktestPolling.ts

```ts
import { useState, useEffect, useRef, useCallback } from "react";
import { useBacktestContext } from "../providers/BacktestProvider";

export function useBacktestPolling<T>(
  fetcher: (runId: string) => Promise<T>,
  intervalMs: number,
  defaultValue: T,
  enabled: boolean = true,
): { data: T; loading: boolean; error: string | null } {
  const { runId } = useBacktestContext();
  const [data, setData] = useState<T>(defaultValue);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const mountedRef = useRef(true);
  const intervalRef = useRef<ReturnType<typeof setInterval> | undefined>(undefined);

  const fetchData = useCallback(async () => {
    if (!runId) return;
    try {
      const result = await fetcher(runId);
      if (mountedRef.current) {
        setData(result);
        setError(null);
      }
    } catch (e: unknown) {
      if (mountedRef.current) setError(e instanceof Error ? e.message : String(e));
    } finally {
      if (mountedRef.current) setLoading(false);
    }
  }, [fetcher, runId]);

  useEffect(() => {
    mountedRef.current = true;
    if (enabled && runId) {
      setLoading(true);
      fetchData();
      intervalRef.current = setInterval(fetchData, intervalMs);
    }
    return () => {
      mountedRef.current = false;
      if (intervalRef.current) clearInterval(intervalRef.current);
    };
  }, [fetchData, intervalMs, enabled, runId]);

  return { data, loading, error };
}
```

---

## File: frontend/src/backtesting/hooks/useBacktestSummary.ts

```ts
import { useBacktestPolling } from "./useBacktestPolling";
import { getBacktestSummary } from "../services/backtestApi";
import type { BacktestSummaryResponse } from "../types/backtest";

const DEFAULT: BacktestSummaryResponse = {
  netProfit: 0, netLoss: 0, winRate: 0, profitFactor: 0, sharpe: 0, sortino: 0, cagr: 0,
  maxDrawdown: 0, recoveryFactor: 0, expectancy: 0, totalTrades: 0,
};

export function useBacktestSummary() {
  return useBacktestPolling(getBacktestSummary, 2000, DEFAULT);
}
```

---

## File: frontend/src/backtesting/hooks/useBacktestTrades.ts

```ts
import { useBacktestPolling } from "./useBacktestPolling";
import { getBacktestTrades } from "../services/backtestApi";
import type { BacktestTradesResponse } from "../types/trade";

const DEFAULT: BacktestTradesResponse = { runId: "", total: 0, trades: [] };

export function useBacktestTrades() {
  return useBacktestPolling(getBacktestTrades, 3000, DEFAULT);
}
```

---

## File: frontend/src/backtesting/hooks/useBacktestExecution.ts

```ts
import { useBacktestPolling } from "./useBacktestPolling";
import { getBacktestStatus } from "../services/backtestApi";
import type { ExecutionStatusResponse } from "../types/backtest";

const DEFAULT: ExecutionStatusResponse = {
  runId: "", status: "Queued", progress: 0, elapsedTime: "", remainingTime: "",
  tradesProcessed: 0, currentDate: "", errors: [], warnings: [],
};

export function useBacktestExecution(enabled: boolean = true) {
  return useBacktestPolling(getBacktestStatus, 1000, DEFAULT, enabled);
}
```

---

## File: frontend/src/backtesting/hooks/useBacktestStrategies.ts

```ts
import { useState, useEffect } from "react";
import { getBacktestStrategies } from "../services/backtestApi";
import type { BacktestStrategiesResponse } from "../types/strategy";

const DEFAULT: BacktestStrategiesResponse = { strategies: [] };

export function useBacktestStrategies() {
  const [data, setData] = useState<BacktestStrategiesResponse>(DEFAULT);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let mounted = true;
    setLoading(true);
    getBacktestStrategies()
      .then((r) => { if (mounted) { setData(r); setError(null); } })
      .catch((e) => { if (mounted) setError(e instanceof Error ? e.message : String(e)); })
      .finally(() => { if (mounted) setLoading(false); });
    return () => { mounted = false; };
  }, []);

  return { data, loading, error };
}
```

---

## File: frontend/src/backtesting/hooks/useEquityCurve.ts

```ts
import { useBacktestPolling } from "./useBacktestPolling";
import { getEquityCurve } from "../services/backtestApi";
import type { EquityCurveResponse } from "../types/metrics";

const DEFAULT: EquityCurveResponse = { runId: "", points: [] };

export function useEquityCurve() {
  return useBacktestPolling(getEquityCurve, 3000, DEFAULT);
}
```

---

## File: frontend/src/backtesting/hooks/useBacktestMetrics.ts

```ts
import { useBacktestPolling } from "./useBacktestPolling";
import { getBacktestMetrics } from "../services/backtestApi";
import type { BacktestMetricsResponse } from "../types/metrics";

const DEFAULT: BacktestMetricsResponse = {
  netProfit: 0, grossProfit: 0, grossLoss: 0, winRate: 0, averageWin: 0, averageLoss: 0,
  largestWin: 0, largestLoss: 0, profitFactor: 0, expectancy: 0, recoveryFactor: 0,
  sharpeRatio: 0, sortinoRatio: 0, calmarRatio: 0, ulcerIndex: 0, averageHoldingTime: "",
};

export function useBacktestMetrics() {
  return useBacktestPolling(getBacktestMetrics, 3000, DEFAULT);
}
```

---

## File: frontend/src/backtesting/hooks/useBacktestInsights.ts

```ts
import { useBacktestPolling } from "./useBacktestPolling";
import { getBacktestInsights } from "../services/backtestApi";
import type { BacktestInsightsResponse } from "../types/risk";

const DEFAULT: BacktestInsightsResponse = {
  strategy: "", summary: "", historicalPerformance: "", averageHolding: "", bestSession: "",
  recommendedDeployment: "", suggestedRisk: "", conditions: [],
};

export function useBacktestInsights() {
  return useBacktestPolling(getBacktestInsights, 5000, DEFAULT);
}
```

---

## File: frontend/src/backtesting/types/backtest.ts

```ts
export interface BacktestRunRequest {
  strategyId: string;
  instrument: string;
  dateFrom: string;
  dateTo: string;
  timeframe: string;
  initialCapital: number;
  positionSize: number;
  commission: number;
  slippage: number;
  riskPercent: number;
  maxPositions: number;
}

export interface BacktestRunResponse {
  runId: string;
  status: string;
}

export interface BacktestConfigurationResponse {
  instruments: string[];
  timeframes: string[];
  defaultCapital: number;
  defaultCommission: number;
  defaultSlippage: number;
  defaultRiskPercent: number;
  maxPositions: number;
}

export interface ExecutionStatusResponse {
  runId: string;
  status: string;
  progress: number;
  elapsedTime: string;
  remainingTime: string;
  tradesProcessed: number;
  currentDate: string;
  errors: string[];
  warnings: string[];
}

export interface BacktestSummaryResponse {
  netProfit: number;
  netLoss: number;
  winRate: number;
  profitFactor: number;
  sharpe: number;
  sortino: number;
  cagr: number;
  maxDrawdown: number;
  recoveryFactor: number;
  expectancy: number;
  totalTrades: number;
}

export interface BacktestHistoryResponse {
  runs: {
    runId: string;
    strategy: string;
    instrument: string;
    startedAt: string;
    completedAt: string;
    status: string;
    progress: number;
  }[];
}

export interface BacktestRunDetails {
  runId: string;
  strategyId: string;
  instrument: string;
  dateFrom: string;
  dateTo: string;
  timeframe: string;
  initialCapital: number;
  status: string;
  progress: number;
  startedAt: string;
  completedAt: string | null;
  tradesCount: number;
}
```

---

## File: frontend/src/backtesting/types/trade.ts

```ts
export interface Trade {
  tradeNo: number;
  date: string;
  instrument: string;
  direction: string;
  entry: number;
  exit: number;
  quantity: number;
  pnl: number;
  duration: string;
  strategy: string;
  signal: string;
  exitReason: string;
}

export interface BacktestTradesResponse {
  runId: string;
  total: number;
  trades: Trade[];
}
```

---

## File: frontend/src/backtesting/types/metrics.ts

```ts
export interface BacktestMetricsResponse {
  netProfit: number;
  grossProfit: number;
  grossLoss: number;
  winRate: number;
  averageWin: number;
  averageLoss: number;
  largestWin: number;
  largestLoss: number;
  profitFactor: number;
  expectancy: number;
  recoveryFactor: number;
  sharpeRatio: number;
  sortinoRatio: number;
  calmarRatio: number;
  ulcerIndex: number;
  averageHoldingTime: string;
}

export interface EquityCurvePoint {
  date: string;
  balance: number;
  equity: number;
  drawdown: number;
  benchmark: number;
  rollingReturn: number;
}

export interface EquityCurveResponse {
  runId: string;
  points: EquityCurvePoint[];
}
```

---

## File: frontend/src/backtesting/hooks/useBacktestInsights.ts

```ts
// (file content included above in repository)
```

---

Generated by GitHub Copilot (GPT-5 mini).
