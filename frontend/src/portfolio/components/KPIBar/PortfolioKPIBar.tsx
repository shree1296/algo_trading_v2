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

