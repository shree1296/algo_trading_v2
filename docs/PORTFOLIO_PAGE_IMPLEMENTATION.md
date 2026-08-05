# Portfolio Page Implementation Source Dump

This file contains the current portfolio page source code and related supporting files as captured from the workspace.

---

## 1) frontend/src/portfolio/PortfolioPage.tsx

```tsx
import { useNavigate } from "react-router-dom";
import PortfolioKPIBar from "./components/KPIBar/PortfolioKPIBar";
import OpenPositionsPanel from "./components/OpenPositions/OpenPositionsPanel";
import PortfolioSummaryPanel from "./components/PortfolioSummary/PortfolioSummaryPanel";
import ClosedTradesPanel from "./components/ClosedTrades/ClosedTradesPanel";
import PnLAnalyticsPanel from "./components/ProfitLoss/PnLAnalyticsPanel";
import CapitalAllocationPanel from "./components/CapitalAllocation/CapitalAllocationPanel";
import DrawdownPanel from "./components/Drawdown/DrawdownPanel";
import PerformanceMetricsPanel from "./components/PerformanceMetrics/PerformanceMetricsPanel";
import EquityCurvePanel from "./components/EquityCurve/EquityCurvePanel";
import RiskSummaryPanel from "./components/RiskSummary/RiskSummaryPanel";
import PortfolioAIInsightsPanel from "./components/AIInsights/PortfolioAIInsightsPanel";

export default function PortfolioPage() {
  const navigate = useNavigate();

  return (
    <div style={{ height: "100vh", width: "100%", background: "#050A14", color: "#F8FAFC", display: "flex", flexDirection: "column", overflow: "hidden" }}>
      {/* Header */}
      <header style={{ height: 48, flexShrink: 0, display: "flex", alignItems: "center", justifyContent: "space-between", padding: "0 16px", borderBottom: "1px solid #262F3D", background: "#0B1220" }}>
        <div style={{ display: "flex", alignItems: "center", gap: 20 }}>
          <div style={{ fontSize: 14, fontWeight: 900, textTransform: "uppercase", letterSpacing: "0.08em", color: "#3B82F6" }}>
            Portfolio & Performance
          </div>
        </div>
        <div style={{ display: "flex", gap: 8 }}>
          <button onClick={() => navigate("/option-analytics")} style={{ background: "transparent", border: "1px solid #262F3D", color: "#94A3B8", borderRadius: 6, padding: "6px 12px", cursor: "pointer", fontSize: 10, fontWeight: 700 }}>
            Option Analytics
          </button>
          <button onClick={() => navigate("/")} style={{ background: "transparent", border: "1px solid #262F3D", color: "#94A3B8", borderRadius: 6, padding: "6px 12px", cursor: "pointer", fontSize: 10, fontWeight: 700 }}>
            Trading Cockpit
          </button>
        </div>
      </header>

      {/* Content */}
      <div style={{ flex: 1, overflow: "auto", padding: "0 14px 220px", boxSizing: "border-box", scrollPaddingBottom: 220 }}>
        {/* KPI Strip */}
        <PortfolioKPIBar />

        {/* Row 1: Open Positions + Portfolio Summary */}
        <div style={{ display: "grid", gridTemplateColumns: "1.6fr 1fr", gap: 8, marginBottom: 8 }}>
          <OpenPositionsPanel />
          <PortfolioSummaryPanel />
        </div>

        {/* Row 2: Closed Trades (full width) */}
        <div style={{ marginBottom: 8 }}>
          <ClosedTradesPanel />
        </div>

        {/* Row 3: P/L Analytics + Capital Allocation */}
        <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 8, marginBottom: 8 }}>
          <PnLAnalyticsPanel />
          <CapitalAllocationPanel />
        </div>

        {/* Row 4: Drawdown + Performance Metrics */}
        <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 8, marginBottom: 8 }}>
          <DrawdownPanel />
          <PerformanceMetricsPanel />
        </div>

        {/* Row 5: Equity Curve (full width) */}
        <div style={{ marginBottom: 8 }}>
          <EquityCurvePanel />
        </div>

        {/* Row 6: Risk Summary (full width) */}
        <div style={{ marginBottom: 8 }}>
          <RiskSummaryPanel />
        </div>

        {/* Row 7: AI Insights */}
        <div style={{ marginBottom: 32, paddingBottom: 24 }}>
          <PortfolioAIInsightsPanel />
        </div>
      </div>
    </div>
  );
}
```

---

## 2) frontend/src/portfolio/components/KPIBar/PortfolioKPIBar.tsx

```tsx
import { memo } from "react";
import { usePortfolioSummary } from "../../hooks/usePortfolioSummary";

function fmtMoney(v: number | null): string {
  if (v === null || v === undefined) return "--";
  return `₹${v.toLocaleString("en-IN", { minimumFractionDigits: 0, maximumFractionDigits: 0 })}`;
}

function fmtPct(v: number | null): string {
  if (v === null || v === undefined) return "--";
  return `${v.toFixed(1)}%`;
}

const _PortfolioKPIBar = memo(function PortfolioKPIBar() {
  const { data, loading } = usePortfolioSummary();

  const items = [
    { label: "Portfolio Value", value: loading ? "--" : fmtMoney(data.portfolioValue), color: "#F8FAFC" },
    { label: "Today's P/L", value: loading ? "--" : fmtMoney(data.todayPnl), color: (data.todayPnl ?? 0) >= 0 ? "#22C55E" : "#EF4444" },
    { label: "Available Capital", value: loading ? "--" : fmtMoney(data.availableCapital), color: "#F8FAFC" },
    { label: "Used Margin", value: loading ? "--" : fmtMoney(data.usedMargin), color: "#F59E0B" },
    { label: "Risk Utilization", value: loading ? "--" : fmtPct(data.riskUtilization), color: (data.riskUtilization ?? 0) > 80 ? "#EF4444" : "#22C55E" },
    { label: "Win Rate", value: loading ? "--" : fmtPct(data.winRate), color: (data.winRate ?? 0) >= 50 ? "#22C55E" : "#EF4444" },
    { label: "Profit Factor", value: loading ? "--" : data.profitFactor?.toFixed(2) ?? "--", color: (data.profitFactor ?? 0) >= 1.5 ? "#22C55E" : "#F59E0B" },
    { label: "Open Positions", value: loading ? "--" : String(data.openPositions), color: data.openPositions > 0 ? "#3B82F6" : "#94A3B8" },
    { label: "Weekly P/L", value: loading ? "--" : fmtMoney(data.weeklyPnl), color: (data.weeklyPnl ?? 0) >= 0 ? "#22C55E" : "#EF4444" },
    { label: "Monthly P/L", value: loading ? "--" : fmtMoney(data.monthlyPnl), color: (data.monthlyPnl ?? 0) >= 0 ? "#22C55E" : "#EF4444" },
  ];

  return (
    <div style={{ display: "grid", gridTemplateColumns: "repeat(10, 1fr)", gap: 6, padding: "8px 0" }}>
      {items.map((item) => (
        <div key={item.label} style={{ background: "#11151C", border: "1px solid #262F3D", borderRadius: 8, padding: "8px 10px", display: "flex", flexDirection: "column", gap: 2 }}>
          <div style={{ color: "#64748B", fontSize: 8, fontWeight: 900, textTransform: "uppercase", letterSpacing: "0.08em" }}>{item.label}</div>
          <div style={{ color: item.color, fontSize: 14, fontWeight: 900, lineHeight: 1.1, fontFamily: "'JetBrains Mono', monospace" }}>{item.value}</div>
        </div>
      ))}
    </div>
  );
});

export default _PortfolioKPIBar;
```

---

## 3) frontend/src/portfolio/components/OpenPositions/OpenPositionsPanel.tsx

```tsx
import { memo, useMemo } from "react";
import { useOpenPositions } from "../../hooks/useOpenPositions";

const _OpenPositionsPanel = memo(function OpenPositionsPanel() {
  const { data, loading } = useOpenPositions();

  const positions = useMemo(() => data.positions ?? [], [data.positions]);

  const headerStyle: React.CSSProperties = {
    color: "#64748B", fontSize: 8, fontWeight: 900, textTransform: "uppercase",
    letterSpacing: "0.06em", padding: "6px 4px", borderBottom: "1px solid #262F3D",
    whiteSpace: "nowrap",
  };

  const cellStyle = (color = "#E2E8F0"): React.CSSProperties => ({
    padding: "4px 4px", fontSize: 10, fontWeight: 700,
    fontFamily: "'JetBrains Mono', monospace", color, textAlign: "right" as const,
    borderBottom: "1px solid #1E293B",
  });

  if (loading && positions.length === 0) {
    return <Panel><div style={{ color: "#64748B", fontSize: 11, textAlign: "center", padding: 20 }}>Loading positions...</div></Panel>;
  }

  if (positions.length === 0) {
    return <Panel><div style={{ color: "#64748B", fontSize: 11, textAlign: "center", padding: 20 }}>No open positions</div></Panel>;
  }

  return (
    <Panel>
      <div style={{ color: "#F8FAFC", fontSize: 10, fontWeight: 900, textTransform: "uppercase", letterSpacing: "0.08em", marginBottom: 6 }}>Open Positions ({positions.length})</div>
      <div style={{ display: "grid", gridTemplateColumns: "80px 60px 50px 70px 70px 70px 80px 70px", gap: 2, ...headerStyle }}>
        <div>Symbol</div><div>Direction</div><div>Qty</div><div>Entry</div><div>Current</div><div>Unrealized</div><div>Today P/L</div><div>Status</div>
      </div>
      <div style={{ maxHeight: 280, overflowY: "auto" }}>
        {positions.map((p, i) => (
          <div key={`${p.symbol}-${i}`} style={{ display: "grid", gridTemplateColumns: "80px 60px 50px 70px 70px 70px 80px 70px", gap: 2 }}>
            <div style={cellStyle("#F59E0B")}>{p.symbol}</div>
            <div style={cellStyle(p.direction === "LONG" ? "#22C55E" : "#EF4444")}>{p.direction}</div>
            <div style={cellStyle()}>{p.quantity}</div>
            <div style={cellStyle()}>{p.averageEntry.toFixed(2)}</div>
            <div style={cellStyle()}>{p.currentPrice.toFixed(2)}</div>
            <div style={cellStyle(p.unrealizedPnl >= 0 ? "#22C55E" : "#EF4444")}>{p.unrealizedPnl >= 0 ? "+" : ""}{p.unrealizedPnl.toFixed(0)}</div>
            <div style={cellStyle(p.todayPnl >= 0 ? "#22C55E" : "#EF4444")}>{p.todayPnl >= 0 ? "+" : ""}{p.todayPnl.toFixed(0)}</div>
            <div style={cellStyle("#94A3B8")}>{p.status}</div>
          </div>
        ))}
      </div>
    </Panel>
  );
});

function Panel({ children }: { children: React.ReactNode }) {
  return (
    <div style={{ background: "#11151C", border: "1px solid #262F3D", borderRadius: 10, padding: "10px 12px", height: "100%", display: "flex", flexDirection: "column" }}>
      {children}
    </div>
  );
}

export default _OpenPositionsPanel;
```

---

## 4) frontend/src/portfolio/components/PortfolioSummary/PortfolioSummaryPanel.tsx

```tsx
import { memo, useMemo } from "react";
import { usePortfolioSummary } from "../../hooks/usePortfolioSummary";

const _PortfolioSummaryPanel = memo(function PortfolioSummaryPanel() {
  const { data, loading } = usePortfolioSummary();

  const metrics = useMemo(() => {
    const m = [
      { label: "Portfolio Value", value: data.portfolioValue, color: "#F8FAFC" },
      { label: "Available Capital", value: data.availableCapital, color: "#F8FAFC" },
      { label: "Used Margin", value: data.usedMargin, color: "#F59E0B" },
      { label: "Exposure", value: data.portfolioValue ? (data.usedMargin ?? 0) : null, color: "#3B82F6" },
      { label: "Win Rate", value: data.winRate ? `${data.winRate.toFixed(1)}%` : "--", color: (data.winRate ?? 0) >= 50 ? "#22C55E" : "#EF4444" },
      { label: "Profit Factor", value: data.profitFactor ? data.profitFactor.toFixed(2) : "--", color: (data.profitFactor ?? 0) >= 1.5 ? "#22C55E" : "#F59E0B" },
      { label: "Daily P/L", value: data.todayPnl, color: (data.todayPnl ?? 0) >= 0 ? "#22C55E" : "#EF4444" },
      { label: "Open Positions", value: String(data.openPositions), color: data.openPositions > 0 ? "#22C55E" : "#94A3B8" },
    ];
    return m.map((item) => ({
      ...item,
      display: typeof item.value === "string" ? item.value : item.value != null ? `₹${item.value.toLocaleString("en-IN", { minimumFractionDigits: 0, maximumFractionDigits: 0 })}` : "--",
    }));
  }, [data]);

  if (loading && !data.portfolioValue) {
    return <Panel><div style={{ color: "#64748B", fontSize: 11, textAlign: "center", padding: 20 }}>Loading summary...</div></Panel>;
  }

  return (
    <Panel>
      <div style={{ color: "#F8FAFC", fontSize: 10, fontWeight: 900, textTransform: "uppercase", letterSpacing: "0.08em", marginBottom: 8 }}>Portfolio Summary</div>
      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 6 }}>
        {metrics.map((m) => (
          <div key={m.label} style={{ background: "#050A14", border: "1px solid #1E293B", borderRadius: 6, padding: "6px 8px" }}>
            <div style={{ color: "#64748B", fontSize: 8, fontWeight: 900, textTransform: "uppercase", letterSpacing: "0.04em" }}>{m.label}</div>
            <div style={{ color: m.color, fontSize: 12, fontWeight: 900, fontFamily: "'JetBrains Mono', monospace" }}>{m.display}</div>
          </div>
        ))}
      </div>
    </Panel>
  );
});

function Panel({ children }: { children: React.ReactNode }) {
  return (
    <div style={{ background: "#11151C", border: "1px solid #262F3D", borderRadius: 10, padding: "10px 12px", height: "100%", display: "flex", flexDirection: "column" }}>
      {children}
    </div>
  );
}

export default _PortfolioSummaryPanel;
```

---

## 5) frontend/src/portfolio/components/ClosedTrades/ClosedTradesPanel.tsx

```tsx
import { memo, useMemo } from "react";
import { useClosedTrades } from "../../hooks/useClosedTrades";

function Panel({ children }: { children: React.ReactNode }) {
  return (
    <div style={{ background: "#11151C", border: "1px solid #262F3D", borderRadius: 10, padding: "10px 14px", display: "flex", flexDirection: "column" }}>
      <div style={{ color: "#F8FAFC", fontSize: 10, fontWeight: 900, textTransform: "uppercase", letterSpacing: "0.08em", marginBottom: 8 }}>
        Closed Trades
      </div>
      {children}
    </div>
  );
}

const _ClosedTradesPanel = memo(function ClosedTradesPanel() {
  const { data, loading } = useClosedTrades();

  const trades = useMemo(() => data.trades ?? [], [data.trades]);

  const headerStyle: React.CSSProperties = {
    position: "sticky", top: 0, zIndex: 2, background: "#0B1220",
    borderBottom: "1px solid #262F3D", padding: "6px 4px",
    color: "#64748B", fontSize: 8, fontWeight: 900,
    textTransform: "uppercase", letterSpacing: "0.06em", whiteSpace: "nowrap",
  };

  if (loading && trades.length === 0) {
    return <Panel><div style={{ color: "#64748B", fontSize: 11, textAlign: "center", padding: 20 }}>Loading closed trades...</div></Panel>;
  }

  return (
    <Panel>
      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr 1fr 60px 60px 60px 80px 60px", gap: 4, ...headerStyle }}>
        <div>Exit Time</div><div>Symbol</div><div>Strategy</div><div>Qty</div><div>P/L</div><div>Result</div><div>Holding</div><div>Reason</div>
      </div>
      <div style={{ maxHeight: 240, overflowY: "auto" }}>
        {trades.slice(-50).map((t, i) => (
          <div key={t.executionId || i} style={{ display: "grid", gridTemplateColumns: "1fr 1fr 1fr 60px 60px 60px 80px 60px", gap: 4, padding: "3px 0", borderBottom: "1px solid #1E293B", fontSize: 9, fontWeight: 700, fontFamily: "'JetBrains Mono', monospace", color: "#E2E8F0" }}>
            <div style={{ color: "#64748B", fontSize: 8 }}>{new Date(t.exitTime).toLocaleTimeString()}</div>
            <div style={{ color: "#F8FAFC" }}>{t.symbol}</div>
            <div style={{ color: "#94A3B8" }}>{t.strategy}</div>
            <div>{t.quantity}</div>
            <div style={{ color: t.profitLoss >= 0 ? "#22C55E" : "#EF4444" }}>₹{t.profitLoss.toLocaleString()}</div>
            <div style={{ color: t.result === "WON" ? "#22C55E" : t.result === "LOST" ? "#EF4444" : "#F59E0B" }}>{t.result}</div>
            <div style={{ color: "#94A3B8" }}>{t.holdingTime > 0 ? `${t.holdingTime}h` : "--"}</div>
            <div style={{ color: "#94A3B8", overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>{t.reason || "--"}</div>
          </div>
        ))}
      </div>
      {trades.length === 0 && !loading && (
        <div style={{ color: "#64748B", fontSize: 11, textAlign: "center", padding: 20 }}>No closed trades yet</div>
      )}
    </Panel>
  );
});

export default _ClosedTradesPanel;
```

---

## 6) frontend/src/portfolio/components/ProfitLoss/PnLAnalyticsPanel.tsx

```tsx
import { memo } from "react";
import { useProfitLossAnalytics } from "../../hooks/useProfitLossAnalytics";

function Panel({ children }: { children: React.ReactNode }) {
  return (
    <div style={{ background: "#11151C", border: "1px solid #262F3D", borderRadius: 10, padding: "10px 12px", height: "100%", display: "flex", flexDirection: "column" }}>
      <div style={{ color: "#F8FAFC", fontSize: 10, fontWeight: 900, textTransform: "uppercase", letterSpacing: "0.08em", marginBottom: 8 }}>P/L Analytics</div>
      {children}
    </div>
  );
}

function Metric({ label, value, color }: { label: string; value: string; color: string }) {
  return (
    <div style={{ background: "#050A14", border: "1px solid #1E293B", borderRadius: 6, padding: "5px 8px" }}>
      <div style={{ color: "#64748B", fontSize: 8, fontWeight: 900, textTransform: "uppercase" }}>{label}</div>
      <div style={{ color, fontSize: 11, fontWeight: 900, fontFamily: "'JetBrains Mono', monospace" }}>{value}</div>
    </div>
  );
}

const _PnLAnalyticsPanel = memo(function PnLAnalyticsPanel() {
  const { data, loading } = useProfitLossAnalytics();

  if (loading && !data.todayPnl) {
    return <Panel><div style={{ color: "#64748B", fontSize: 11, textAlign: "center", padding: 20 }}>Loading P/L...</div></Panel>;
  }

  const items = [
    { label: "Today", value: data.todayPnl != null ? `₹${data.todayPnl.toLocaleString()}` : "--", color: (data.todayPnl ?? 0) >= 0 ? "#22C55E" : "#EF4444" },
    { label: "This Week", value: data.weeklyPnl != null ? `₹${data.weeklyPnl.toLocaleString()}` : "--", color: (data.weeklyPnl ?? 0) >= 0 ? "#22C55E" : "#EF4444" },
    { label: "This Month", value: data.monthlyPnl != null ? `₹${data.monthlyPnl.toLocaleString()}` : "--", color: (data.monthlyPnl ?? 0) >= 0 ? "#22C55E" : "#EF4444" },
    { label: "This Year", value: data.yearlyPnl != null ? `₹${data.yearlyPnl.toLocaleString()}` : "--", color: (data.yearlyPnl ?? 0) >= 0 ? "#22C55E" : "#EF4444" },
    { label: "Gross Profit", value: `₹${data.grossProfit.toLocaleString()}`, color: "#22C55E" },
    { label: "Gross Loss", value: `₹${data.grossLoss.toLocaleString()}`, color: "#EF4444" },
    { label: "Avg Win", value: `₹${data.averageWin.toLocaleString()}`, color: "#22C55E" },
    { label: "Avg Loss", value: `₹${data.averageLoss.toLocaleString()}`, color: "#EF4444" },
    { label: "Largest Win", value: `₹${data.largestWin.toLocaleString()}`, color: "#22C55E" },
    { label: "Largest Loss", value: `₹${data.largestLoss.toLocaleString()}`, color: "#EF4444" },
    { label: "Expectancy", value: data.expectancy.toFixed(2), color: data.expectancy >= 0 ? "#22C55E" : "#EF4444" },
  ];

  return (
    <Panel>
      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 4 }}>
        {items.map((item) => (
          <Metric key={item.label} label={item.label} value={item.value} color={item.color} />
        ))}
      </div>
    </Panel>
  );
});

export default _PnLAnalyticsPanel;
```

---

## 7) frontend/src/portfolio/components/CapitalAllocation/CapitalAllocationPanel.tsx

```tsx
import { memo } from "react";
import { useCapitalAllocation } from "../../hooks/useCapitalAllocation";

function Panel({ children }: { children: React.ReactNode }) {
  return (
    <div style={{ background: "#11151C", border: "1px solid #262F3D", borderRadius: 10, padding: "10px 12px", height: "100%", display: "flex", flexDirection: "column" }}>
      <div style={{ color: "#F8FAFC", fontSize: 10, fontWeight: 900, textTransform: "uppercase", letterSpacing: "0.08em", marginBottom: 8 }}>Capital Allocation</div>
      {children}
    </div>
  );
}

function ProgressBar({ label, value, color }: { label: string; value: number; color: string }) {
  return (
    <div style={{ marginBottom: 6 }}>
      <div style={{ display: "flex", justifyContent: "space-between", fontSize: 9, fontWeight: 700, marginBottom: 2 }}>
        <span style={{ color: "#94A3B8" }}>{label}</span>
        <span style={{ color }}>{value.toFixed(1)}%</span>
      </div>
      <div style={{ background: "#1E293B", borderRadius: 4, height: 4, overflow: "hidden" }}>
        <div style={{ background: color, width: `${Math.min(value, 100)}%`, height: "100%", borderRadius: 4, transition: "width 0.3s" }} />
      </div>
    </div>
  );
}

const _CapitalAllocationPanel = memo(function CapitalAllocationPanel() {
  const { data, loading } = useCapitalAllocation();

  if (loading && !data.totalCapital) {
    return <Panel><div style={{ color: "#64748B", fontSize: 11, textAlign: "center", padding: 20 }}>Loading allocation...</div></Panel>;
  }

  return (
    <Panel>
      {/* Summary cards */}
      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 4, marginBottom: 10 }}>
        <div style={{ background: "#050A14", border: "1px solid #1E293B", borderRadius: 6, padding: "5px 8px" }}>
          <div style={{ color: "#64748B", fontSize: 8, fontWeight: 900, textTransform: "uppercase" }}>Available</div>
          <div style={{ color: "#22C55E", fontSize: 12, fontWeight: 900, fontFamily: "'JetBrains Mono', monospace" }}>
            {data.availableCapital != null ? `₹${data.availableCapital.toLocaleString()}` : "--"}
          </div>
        </div>
        <div style={{ background: "#050A14", border: "1px solid #1E293B", borderRadius: 6, padding: "5px 8px" }}>
          <div style={{ color: "#64748B", fontSize: 8, fontWeight: 900, textTransform: "uppercase" }}>Used Margin</div>
          <div style={{ color: "#F59E0B", fontSize: 12, fontWeight: 900, fontFamily: "'JetBrains Mono', monospace" }}>
            {data.usedMargin != null ? `₹${data.usedMargin.toLocaleString()}` : "--"}
          </div>
        </div>
      </div>

      {/* Sector Allocation */}
      {Object.keys(data.sectorAllocation).length > 0 && (
        <div style={{ marginBottom: 8 }}>
          <div style={{ color: "#64748B", fontSize: 8, fontWeight: 900, textTransform: "uppercase", marginBottom: 4 }}>Sector Allocation</div>
          {Object.entries(data.sectorAllocation).map(([k, v]) => (
            <ProgressBar key={k} label={k} value={v} color="#3B82F6" />
          ))}
        </div>
      )}

      {/* Strategy Allocation */}
      {Object.keys(data.strategyAllocation).length > 0 && (
        <div style={{ marginBottom: 8 }}>
          <div style={{ color: "#64748B", fontSize: 8, fontWeight: 900, textTransform: "uppercase", marginBottom: 4 }}>Strategy Allocation</div>
          {Object.entries(data.strategyAllocation).map(([k, v]) => (
            <ProgressBar key={k} label={k} value={v} color="#A855F7" />
          ))}
        </div>
      )}

      {/* Instrument Allocation */}
      {Object.keys(data.instrumentAllocation).length > 0 && (
        <div>
          <div style={{ color: "#64748B", fontSize: 8, fontWeight: 900, textTransform: "uppercase", marginBottom: 4 }}>Instrument Allocation</div>
          {Object.entries(data.instrumentAllocation).map(([k, v]) => (
            <ProgressBar key={k} label={k} value={v} color="#F59E0B" />
          ))}
        </div>
      )}
    </Panel>
  );
});

export default _CapitalAllocationPanel;
```

---

## 8) frontend/src/portfolio/components/AIInsights/PortfolioAIInsightsPanel.tsx

```tsx
import { memo } from "react";
import { usePortfolioInsights } from "../../hooks/usePortfolioInsights";

function Panel({ children }: { children: React.ReactNode }) {
  return (
    <div style={{ background: "#11151C", border: "1px solid #262F3D", borderRadius: 10, padding: "16px 16px 20px", boxSizing: "border-box", width: "100%", minHeight: 220 }}>
      <div style={{ color: "#F8FAFC", fontSize: 10, fontWeight: 900, textTransform: "uppercase", letterSpacing: "0.08em", marginBottom: 10 }}>
        AI Portfolio Insights
      </div>
      <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
        {children}
      </div>
    </div>
  );
}

const _PortfolioAIInsightsPanel = memo(function PortfolioAIInsightsPanel() {
  const { data, loading } = usePortfolioInsights();

  if (loading && !data.bias) {
    return (
      <Panel>
        <div style={{ color: "#64748B", fontSize: 11, textAlign: "center", padding: 20 }}>Loading insights...</div>
      </Panel>
    );
  }

  return (
    <Panel>
      {/* Bias badge */}
      <div style={{ display: "flex", alignItems: "center", gap: 8, flexWrap: "wrap" }}>
        <div
          style={{
            background: data.bias === "Well Balanced" ? "#22C55E20" : data.bias === "Overexposed" ? "#EF444420" : "#3B82F620",
            border: `1px solid ${data.bias === "Well Balanced" ? "#22C55E" : data.bias === "Overexposed" ? "#EF4444" : "#3B82F6"}`,
            borderRadius: 999, padding: "3px 12px",
            color: data.bias === "Well Balanced" ? "#22C55E" : data.bias === "Overexposed" ? "#EF4444" : "#3B82F6",
            fontSize: 11, fontWeight: 900, textTransform: "uppercase", letterSpacing: "0.08em",
          }}
        >
          {data.bias || "Neutral"}
        </div>
        <div
          style={{
            background: "#0B1220", border: "1px solid #262F3D", borderRadius: 999,
            padding: "3px 8px",
            color: data.confidence >= 90 ? "#22C55E" : data.confidence >= 80 ? "#3B82F6" : "#F59E0B",
            fontSize: 10, fontWeight: 900,
          }}
        >
          {data.confidence.toFixed(0)}%
        </div>
      </div>

      {/* Summary */}
      {data.summary && (
        <div
          style={{
            background: "#050A14", border: "1px solid #1E293B", borderRadius: 8,
            padding: "8px 10px",
            color: "#CBD5E1", fontSize: 11, fontWeight: 600, lineHeight: 1.5,
          }}
        >
          {data.summary}
        </div>
      )}

      {/* Recommendation */}
      {data.recommendation && (
        <div>
          <div style={{ color: "#64748B", fontSize: 8, fontWeight: 900, textTransform: "uppercase", marginBottom: 2 }}>Recommendation</div>
          <div style={{ color: "#F59E0B", fontSize: 11, fontWeight: 700, lineHeight: 1.4 }}>{data.recommendation}</div>
        </div>
      )}

      {/* Factors */}
      {data.factors.length > 0 && (
        <div>
          <div style={{ color: "#64748B", fontSize: 8, fontWeight: 900, textTransform: "uppercase", marginBottom: 6 }}>Key Factors</div>
          <div style={{ display: "flex", flexWrap: "wrap", gap: 4 }}>
            {data.factors.map((factor, i) => (
              <span
                key={i}
                style={{
                  background: "#3B82F61A", border: "1px solid #3B82F633",
                  borderRadius: 4, padding: "2px 8px",
                  color: "#60A5FA", fontSize: 9, fontWeight: 700,
                }}
              >
                {factor}
              </span>
            ))}
          </div>
        </div>
      )}
    </Panel>
  );
});

export default _PortfolioAIInsightsPanel;
```

---

## 9) frontend/src/portfolio/components/Drawdown/DrawdownPanel.tsx

```tsx
import { memo } from "react";
import { useDrawdown } from "../../hooks/useDrawdown";

function Panel({ children }: { children: React.ReactNode }) {
  return (
    <div style={{ background: "#11151C", border: "1px solid #262F3D", borderRadius: 10, padding: "10px 12px", height: "100%", display: "flex", flexDirection: "column" }}>
      <div style={{ color: "#F8FAFC", fontSize: 10, fontWeight: 900, textTransform: "uppercase", letterSpacing: "0.08em", marginBottom: 8 }}>Drawdown</div>
      {children}
    </div>
  );
}

function Metric({ label, value, color }: { label: string; value: string; color: string }) {
  return (
    <div style={{ background: "#050A14", border: "1px solid #1E293B", borderRadius: 6, padding: "5px 8px" }}>
      <div style={{ color: "#64748B", fontSize: 8, fontWeight: 900, textTransform: "uppercase" }}>{label}</div>
      <div style={{ color, fontSize: 11, fontWeight: 900, fontFamily: "'JetBrains Mono', monospace" }}>{value}</div>
    </div>
  );
}

const _DrawdownPanel = memo(function DrawdownPanel() {
  const { data, loading } = useDrawdown();

  if (loading && data.currentDrawdown === null) {
    return <Panel><div style={{ color: "#64748B", fontSize: 11, textAlign: "center", padding: 20 }}>Loading drawdown...</div></Panel>;
  }

  const ddColor = (v: number | null) => {
    if (v === null) return "#94A3B8";
    if (v > 15) return "#EF4444";
    if (v > 5) return "#F59E0B";
    return "#22C55E";
  };

  return (
    <Panel>
      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 4, marginBottom: 8 }}>
        <Metric label="Current" value={data.currentDrawdown != null ? `${data.currentDrawdown.toFixed(1)}%` : "--"} color={ddColor(data.currentDrawdown)} />
        <Metric label="Max" value={data.maximumDrawdown != null ? `${data.maximumDrawdown.toFixed(1)}%` : "--"} color={ddColor(data.maximumDrawdown)} />
        <Metric label="Intraday" value={data.intradayDrawdown != null ? `${data.intradayDrawdown.toFixed(1)}%` : "--"} color={ddColor(data.intradayDrawdown)} />
        <Metric label="Weekly" value={data.weeklyDrawdown != null ? `${data.weeklyDrawdown.toFixed(1)}%` : "--"} color={ddColor(data.weeklyDrawdown)} />
        <Metric label="Recovery" value={data.recovery != null ? `${data.recovery.toFixed(1)}%` : "--"} color={data.recovery && data.recovery > 0 ? "#22C55E" : "#94A3B8"} />
        <Metric label="Duration" value={data.drawdownDuration > 0 ? `${data.drawdownDuration}d` : "--"} color="#F59E0B" />
      </div>

      {/* Risk Limit */}
      <div style={{ borderTop: "1px solid #1E293B", paddingTop: 8 }}>
        <div style={{ color: "#64748B", fontSize: 8, fontWeight: 900, textTransform: "uppercase", marginBottom: 4 }}>Risk Limit</div>
        <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 4 }}>
          <Metric label="Limit" value={data.riskLimit != null ? `${data.riskLimit.toFixed(0)}%` : "--"} color="#F8FAFC" />
          <Metric label="Usage" value={data.currentUsage != null ? `${data.currentUsage.toFixed(1)}%` : "--"} color={data.currentUsage != null && data.currentUsage > 80 ? "#EF4444" : "#22C55E"} />
          <Metric label="Remaining" value={data.remainingCapacity != null ? `${data.remainingCapacity.toFixed(1)}%` : "--"} color={data.remainingCapacity != null && data.remainingCapacity < 20 ? "#EF4444" : "#22C55E"} />
        </div>
      </div>
    </Panel>
  );
});

export default _DrawdownPanel;
```

---

## 10) frontend/src/portfolio/components/PerformanceMetrics/PerformanceMetricsPanel.tsx

```tsx
import { memo } from "react";
import { usePerformanceMetrics } from "../../hooks/usePerformanceMetrics";

function Panel({ children }: { children: React.ReactNode }) {
  return (
    <div style={{ background: "#11151C", border: "1px solid #262F3D", borderRadius: 10, padding: "10px 12px", height: "100%", display: "flex", flexDirection: "column" }}>
      <div style={{ color: "#F8FAFC", fontSize: 10, fontWeight: 900, textTransform: "uppercase", letterSpacing: "0.08em", marginBottom: 8 }}>Performance Metrics</div>
      {children}
    </div>
  );
}

function Metric({ label, value, color }: { label: string; value: string; color: string }) {
  return (
    <div style={{ background: "#050A14", border: "1px solid #1E293B", borderRadius: 6, padding: "5px 8px" }}>
      <div style={{ color: "#64748B", fontSize: 8, fontWeight: 900, textTransform: "uppercase" }}>{label}</div>
      <div style={{ color, fontSize: 11, fontWeight: 900, fontFamily: "'JetBrains Mono', monospace" }}>{value}</div>
    </div>
  );
}

const _PerformanceMetricsPanel = memo(function PerformanceMetricsPanel() {
  const { data, loading } = usePerformanceMetrics();

  if (loading && data.winRate === 0) {
    return <Panel><div style={{ color: "#64748B", fontSize: 11, textAlign: "center", padding: 20 }}>Loading metrics...</div></Panel>;
  }

  const wrColor = (v: number) => {
    if (v >= 60) return "#22C55E";
    if (v >= 40) return "#F59E0B";
    return "#EF4444";
  };

  const pfColor = (v: number) => {
    if (v >= 1.5) return "#22C55E";
    if (v >= 1) return "#F59E0B";
    return "#EF4444";
  };

  const srColor = (v: number | null) => {
    if (v === null) return "#94A3B8";
    if (v >= 1) return "#22C55E";
    if (v >= 0) return "#F59E0B";
    return "#EF4444";
  };

  return (
    <Panel>
      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 4 }}>
        <Metric label="Win Rate" value={`${data.winRate.toFixed(1)}%`} color={wrColor(data.winRate)} />
        <Metric label="Profit Factor" value={data.profitFactor.toFixed(2)} color={pfColor(data.profitFactor)} />
        <Metric label="Expectancy" value={data.expectancy.toFixed(2)} color={data.expectancy >= 0 ? "#22C55E" : "#EF4444"} />
        <Metric label="Avg Win" value={`₹${data.averageWin.toLocaleString()}`} color="#22C55E" />
        <Metric label="Avg Loss" value={`₹${data.averageLoss.toLocaleString()}`} color="#EF4444" />
        <Metric label="Risk Reward" value={data.riskReward.toFixed(2)} color={data.riskReward >= 1.5 ? "#22C55E" : "#F59E0B"} />
        <Metric label="Sharpe" value={data.sharpeRatio != null ? data.sharpeRatio.toFixed(2) : "--"} color={srColor(data.sharpeRatio)} />
        <Metric label="Sortino" value={data.sortinoRatio != null ? data.sortinoRatio.toFixed(2) : "--"} color={srColor(data.sortinoRatio)} />
        <Metric label="Calmar" value={data.calmarRatio != null ? data.calmarRatio.toFixed(2) : "--"} color={srColor(data.calmarRatio)} />
        <Metric label="Recovery" value={data.recoveryFactor != null ? data.recoveryFactor.toFixed(2) : "--"} color={data.recoveryFactor != null && data.recoveryFactor > 1 ? "#22C55E" : "#F59E0B"} />
      </div>
    </Panel>
  );
});

export default _PerformanceMetricsPanel;
```

---

## 11) frontend/src/portfolio/components/EquityCurve/EquityCurvePanel.tsx

```tsx
import { memo, useState } from "react";
import { useEquityCurve } from "../../hooks/useEquityCurve";

const TIMEFRAMES = ["1D", "1W", "1M", "3M", "6M", "1Y", "All"];

function Panel({ children }: { children: React.ReactNode }) {
  return (
    <div style={{ background: "#11151C", border: "1px solid #262F3D", borderRadius: 10, padding: "10px 14px" }}>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 8 }}>
        <div style={{ color: "#F8FAFC", fontSize: 10, fontWeight: 900, textTransform: "uppercase", letterSpacing: "0.08em" }}>
          Equity Curve
        </div>
      </div>
      {children}
    </div>
  );
}

const _EquityCurvePanel = memo(function EquityCurvePanel() {
  const { data, loading } = useEquityCurve();
  const [timeframe, setTimeframe] = useState("1M");

  const points = data.points ?? [];

  // Filter points by timeframe
  const filtered = (() => {
    if (points.length === 0) return [];
    if (timeframe === "All") return points;

    const now = Date.now();
    const msMap: Record<string, number> = {
      "1D": 86400000, "1W": 604800000, "1M": 2592000000,
      "3M": 7776000000, "6M": 15552000000, "1Y": 31536000000,
    };
    const cutoff = now - (msMap[timeframe] ?? 2592000000);
    return points.filter((p) => new Date(p.time).getTime() >= cutoff);
  })();

  // Simple ASCII equity chart when no canvas available
  const maxEquity = filtered.length > 0 ? Math.max(...filtered.map((p) => p.equity)) : 0;
  const minEquity = filtered.length > 0 ? Math.min(...filtered.map((p) => p.equity)) : 0;
  const range = maxEquity - minEquity || 1;

  if (loading && points.length === 0) {
    return (
      <Panel>
        <div style={{ color: "#64748B", fontSize: 11, textAlign: "center", padding: 30 }}>Loading equity curve...</div>
      </Panel>
    );
  }

  return (
    <Panel>
      {/* Timeframe selector */}
      <div style={{ display: "flex", gap: 4, marginBottom: 8 }}>
        {TIMEFRAMES.map((tf) => (
          <button
            key={tf}
            onClick={() => setTimeframe(tf)}
            style={{
              background: timeframe === tf ? "#1E293B" : "transparent",
              border: timeframe === tf ? "1px solid #3B82F6" : "1px solid #262F3D",
              color: timeframe === tf ? "#60A5FA" : "#64748B",
              borderRadius: 4, padding: "2px 6px", fontSize: 8, fontWeight: 700, cursor: "pointer",
            }}
          >
            {tf}
          </button>
        ))}
      </div>

      {/* Mini bar chart representation */}
      <div style={{ display: "flex", alignItems: "flex-end", gap: 2, height: 120, padding: "4px 0" }}>
        {filtered.slice(-60).map((p, i) => {
          const h = ((p.equity - minEquity) / range) * 100;
          return (
            <div
              key={i}
              title={`${p.time}: ₹${p.equity.toLocaleString()}`}
              style={{
                flex: 1, background: p.drawdown > 0 ? "#EF444480" : "#22C55E80",
                height: `${Math.max(h, 2)}%`, borderRadius: "2px 2px 0 0",
                minWidth: 2, transition: "height 0.3s",
              }}
            />
          );
        })}
      </div>

      {/* Summary stats */}
      {filtered.length > 0 && (
        <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr 1fr", gap: 4, marginTop: 8 }}>
          <div style={{ background: "#050A14", border: "1px solid #1E293B", borderRadius: 6, padding: "4px 6px" }}>
            <div style={{ color: "#64748B", fontSize: 7, fontWeight: 900, textTransform: "uppercase" }}>Equity</div>
            <div style={{ color: "#F8FAFC", fontSize: 10, fontWeight: 900 }}>₹{filtered[filtered.length - 1]?.equity.toLocaleString() ?? "--"}</div>
          </div>
          <div style={{ background: "#050A14", border: "1px solid #1E293B", borderRadius: 6, padding: "4px 6px" }}>
            <div style={{ color: "#64748B", fontSize: 7, fontWeight: 900, textTransform: "uppercase" }}>Balance</div>
            <div style={{ color: "#F8FAFC", fontSize: 10, fontWeight: 900 }}>₹{filtered[filtered.length - 1]?.balance.toLocaleString() ?? "--"}</div>
          </div>
          <div style={{ background: "#050A14", border: "1px solid #1E293B", borderRadius: 6, padding: "4px 6px" }}>
            <div style={{ color: "#64748B", fontSize: 7, fontWeight: 900, textTransform: "uppercase" }}>Drawdown</div>
            <div style={{ color: "#EF4444", fontSize: 10, fontWeight: 900 }}>{filtered[filtered.length - 1]?.drawdown.toFixed(1) ?? "--"}%</div>
          </div>
        </div>
      )}
    </Panel>
  );
});

export default _EquityCurvePanel;
```

---

## 12) frontend/src/portfolio/components/RiskSummary/RiskSummaryPanel.tsx

```tsx
import { memo } from "react";
import { usePortfolioRisk } from "../../hooks/usePortfolioRisk";

function Panel({ children }: { children: React.ReactNode }) {
  return (
    <div style={{ background: "#11151C", border: "1px solid #262F3D", borderRadius: 10, padding: "10px 14px" }}>
      <div style={{ color: "#F8FAFC", fontSize: 10, fontWeight: 900, textTransform: "uppercase", letterSpacing: "0.08em", marginBottom: 8 }}>Risk Summary</div>
      {children}
    </div>
  );
}

function Metric({ label, value, color }: { label: string; value: string; color: string }) {
  return (
    <div style={{ background: "#050A14", border: "1px solid #1E293B", borderRadius: 6, padding: "5px 8px" }}>
      <div style={{ color: "#64748B", fontSize: 8, fontWeight: 900, textTransform: "uppercase" }}>{label}</div>
      <div style={{ color, fontSize: 11, fontWeight: 900, fontFamily: "'JetBrains Mono', monospace" }}>{value}</div>
    </div>
  );
}

const _RiskSummaryPanel = memo(function RiskSummaryPanel() {
  const { data, loading } = usePortfolioRisk();

  if (loading && data.netDelta === 0) {
    return <Panel><div style={{ color: "#64748B", fontSize: 11, textAlign: "center", padding: 20 }}>Loading risk...</div></Panel>;
  }

  const heatColor = (v: number | null) => {
    if (v === null) return "#94A3B8";
    if (v > 70) return "#EF4444";
    if (v > 40) return "#F59E0B";
    return "#22C55E";
  };

  const greekColor = (v: number) => {
    if (v > 0) return "#22C55E";
    if (v < 0) return "#EF4444";
    return "#94A3B8";
  };

  return (
    <Panel>
      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr 1fr", gap: 4, marginBottom: 8 }}>
        <Metric label="Portfolio Heat" value={data.portfolioHeat != null ? `${data.portfolioHeat.toFixed(0)}%` : "--"} color={heatColor(data.portfolioHeat)} />
        <Metric label="Exposure" value={data.exposure != null ? `₹${data.exposure.toLocaleString()}` : "--"} color="#F8FAFC" />
        <Metric label="Concentration" value={data.concentrationRisk != null ? `${data.concentrationRisk.toFixed(1)}%` : "--"} color={data.concentrationRisk != null && data.concentrationRisk > 30 ? "#EF4444" : "#22C55E"} />
      </div>

      {/* Greeks */}
      <div style={{ borderTop: "1px solid #1E293B", paddingTop: 8, marginBottom: 8 }}>
        <div style={{ color: "#64748B", fontSize: 8, fontWeight: 900, textTransform: "uppercase", marginBottom: 4 }}>Portfolio Greeks</div>
        <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr 1fr 1fr", gap: 4 }}>
          <Metric label="Net Delta" value={data.netDelta.toFixed(2)} color={greekColor(data.netDelta)} />
          <Metric label="Net Gamma" value={data.netGamma.toFixed(2)} color={greekColor(data.netGamma)} />
          <Metric label="Net Theta" value={data.netTheta.toFixed(2)} color={greekColor(data.netTheta)} />
          <Metric label="Net Vega" value={data.netVega.toFixed(2)} color={greekColor(data.netVega)} />
        </div>
      </div>

      {/* Correlation & Diversification */}
      <div style={{ borderTop: "1px solid #1E293B", paddingTop: 8 }}>
        <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 4 }}>
          <Metric label="Correlation" value={data.correlation != null ? data.correlation.toFixed(2) : "--"} color={data.correlation != null && Math.abs(data.correlation) > 0.7 ? "#EF4444" : "#22C55E"} />
          <Metric label="Diversification" value={data.diversification != null ? `${data.diversification.toFixed(1)}%` : "--"} color={data.diversification != null && data.diversification > 70 ? "#22C55E" : "#F59E0B"} />
        </div>
      </div>
    </Panel>
  );
});

export default _RiskSummaryPanel;
```

---

## 13) frontend/src/portfolio/hooks/usePortfolioPolling.ts

```ts
import { useState, useEffect, useRef, useCallback } from "react";

export function usePortfolioPolling<T>(
  fetcher: () => Promise<T>,
  intervalMs: number,
  defaultValue: T
): { data: T; loading: boolean; error: string | null } {
  const [data, setData] = useState<T>(defaultValue);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const intervalRef = useRef<ReturnType<typeof setInterval> | undefined>(undefined);
  const mountedRef = useRef(true);

  const fetchData = useCallback(async () => {
    try {
      const result = await fetcher();
      if (mountedRef.current) {
        setData(result);
        setError(null);
      }
    } catch (e: unknown) {
      if (mountedRef.current) {
        setError(e instanceof Error ? e.message : String(e));
      }
    } finally {
      if (mountedRef.current) setLoading(false);
    }
  }, [fetcher]);

  useEffect(() => {
    mountedRef.current = true;
    setLoading(true);
    fetchData();

    intervalRef.current = setInterval(fetchData, intervalMs);

    return () => {
      mountedRef.current = false;
      if (intervalRef.current) clearInterval(intervalRef.current);
    };
  }, [fetchData, intervalMs]);

  return { data, loading, error };
}
```

---

## 14) frontend/src/portfolio/hooks/usePortfolioInsights.ts

```ts
import { usePortfolioPolling } from "./usePortfolioPolling";
import { getPortfolioInsights } from "../services/portfolioApi";
import type { PortfolioInsightsResponse } from "../types/risk";

const DEFAULT: PortfolioInsightsResponse = {
  bias: "", summary: "", recommendation: "", confidence: 0,
  factors: [], updatedAt: "",
};

export function usePortfolioInsights() {
  return usePortfolioPolling(getPortfolioInsights, 5000, DEFAULT);
}
```

---

## 15) frontend/src/portfolio/services/portfolioApi.ts

```ts
import axios from "axios";
import { API_BASE } from "../../config/api";
import type { PortfolioSummaryResponse } from "../types/portfolio";
import type { OpenPositionsResponse } from "../types/position";
import type { ClosedTradesResponse } from "../types/trade";
import type { PnLAnalyticsResponse, PerformanceMetricsResponse } from "../types/performance";
import type { CapitalAllocationResponse } from "../types/capital";
import type { DrawdownResponse, PortfolioRiskResponse, EquityCurveResponse, PortfolioInsightsResponse } from "../types/risk";

const api = axios.create({
  baseURL: API_BASE,
  timeout: 15000,
});

export async function getPortfolioSummary(): Promise<PortfolioSummaryResponse> {
  const resp = await api.get("/api/v2/portfolio/summary");
  return resp.data;
}

export async function getOpenPositions(): Promise<OpenPositionsResponse> {
  const resp = await api.get("/api/v2/portfolio/open-positions");
  return resp.data;
}

export async function getClosedTrades(): Promise<ClosedTradesResponse> {
  const resp = await api.get("/api/v2/portfolio/closed-trades");
  return resp.data;
}

export async function getProfitLossAnalytics(): Promise<PnLAnalyticsResponse> {
  const resp = await api.get("/api/v2/portfolio/profit-loss");
  return resp.data;
}

export async function getCapitalAllocation(): Promise<CapitalAllocationResponse> {
  const resp = await api.get("/api/v2/portfolio/capital");
  return resp.data;
}

export async function getDrawdown(): Promise<DrawdownResponse> {
  const resp = await api.get("/api/v2/portfolio/drawdown");
  return resp.data;
}

export async function getPerformanceMetrics(): Promise<PerformanceMetricsResponse> {
  const resp = await api.get("/api/v2/portfolio/performance");
  return resp.data;
}

export async function getEquityCurve(): Promise<EquityCurveResponse> {
  const resp = await api.get("/api/v2/portfolio/equity-curve");
  return resp.data;
}

export async function getPortfolioRisk(): Promise<PortfolioRiskResponse> {
  const resp = await api.get("/api/v2/portfolio/risk");
  return resp.data;
}

export async function getPortfolioInsights(): Promise<PortfolioInsightsResponse> {
  const resp = await api.get("/api/v2/portfolio/insights");
  return resp.data;
}
```

---

## 16) frontend/src/portfolio/types/risk.ts

```ts
export interface DrawdownResponse {
  currentDrawdown: number | null;
  maximumDrawdown: number | null;
  intradayDrawdown: number | null;
  weeklyDrawdown: number | null;
  recovery: number | null;
  drawdownDuration: number;
  riskLimit: number | null;
  currentUsage: number | null;
  remainingCapacity: number | null;
  updatedAt: string;
}

export interface PortfolioRiskResponse {
  portfolioHeat: number | null;
  netDelta: number;
  netGamma: number;
  netTheta: number;
  netVega: number;
  exposure: number | null;
  correlation: number | null;
  diversification: number | null;
  concentrationRisk: number | null;
  updatedAt: string;
}

export interface EquityCurveResponse {
  points: EquityPoint[];
  updatedAt: string;
}

export interface EquityPoint {
  time: string;
  equity: number;
  balance: number;
  drawdown: number;
  rollingReturn: number;
}

export interface PortfolioInsightsResponse {
  bias: string;
  summary: string;
  recommendation: string;
  confidence: number;
  factors: string[];
  updatedAt: string;
}
```

---

## 17) frontend/src/portfolio/types/portfolio.ts

```ts
export interface PortfolioSummaryResponse {
  portfolioValue: number | null;
  todayPnl: number | null;
  availableCapital: number | null;
  usedMargin: number | null;
  riskUtilization: number | null;
  winRate: number | null;
  profitFactor: number | null;
  openPositions: number;
  weeklyPnl: number | null;
  monthlyPnl: number | null;
  updatedAt: string;
}

export interface PortfolioSummaryData {
  totalCapital: number | null;
  availableCapital: number | null;
  usedMargin: number | null;
  exposure: number | null;
  leverage: number | null;
  cashBalance: number | null;
  realizedPnl: number | null;
  unrealizedPnl: number | null;
  netPortfolioValue: number | null;
  updatedAt: string;
}
```

---

## 18) frontend/src/portfolio/types/position.ts

```ts
export interface OpenPosition {
  symbol: string;
  instrument: string;
  direction: string;
  quantity: number;
  averageEntry: number;
  currentPrice: number;
  unrealizedPnl: number;
  todayPnl: number;
  target: number | null;
  stop: number | null;
  holdingTime: number;
  risk: number;
  status: string;
  entryTime: string;
}

export interface OpenPositionsResponse {
  positions: OpenPosition[];
  count: number;
  updatedAt: string;
}
```

---

## 19) frontend/src/portfolio/types/trade.ts

```ts
export interface ClosedTrade {
  exitTime: string;
  entryTime: string;
  symbol: string;
  strategy: string;
  direction: string;
  quantity: number;
  entry: number;
  exit: number;
  profitLoss: number;
  holdingTime: number;
  result: string;
  reason: string;
  executionId: string;
}

export interface ClosedTradesResponse {
  trades: ClosedTrade[];
  count: number;
  updatedAt: string;
}
```

---

## 20) frontend/src/portfolio/types/performance.ts

```ts
export interface PnLAnalyticsResponse {
  todayPnl: number | null;
  weeklyPnl: number | null;
  monthlyPnl: number | null;
  yearlyPnl: number | null;
  grossProfit: number;
  grossLoss: number;
  averageWin: number;
  averageLoss: number;
  largestWin: number;
  largestLoss: number;
  expectancy: number;
  updatedAt: string;
}

export interface PerformanceMetricsResponse {
  winRate: number;
  profitFactor: number;
  expectancy: number;
  averageWin: number;
  averageLoss: number;
  riskReward: number;
  recoveryFactor: number | null;
  sharpeRatio: number | null;
  sortinoRatio: number | null;
  calmarRatio: number | null;
  updatedAt: string;
}
```

---

## 21) frontend/src/portfolio/types/capital.ts

```ts
export interface CapitalAllocationResponse {
  totalCapital: number | null;
  availableCapital: number | null;
  usedMargin: number | null;
  reservedMargin: number;
  cash: number | null;
  openRisk: number | null;
  sectorAllocation: Record<string, number>;
  strategyAllocation: Record<string, number>;
  instrumentAllocation: Record<string, number>;
  updatedAt: string;
}
```
