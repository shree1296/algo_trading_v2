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

