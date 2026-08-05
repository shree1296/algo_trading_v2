import { memo } from "react";
import { useBacktestRisk } from "../../hooks/useBacktestRisk";

function fmtPct(v: number): string {
  return `${v.toFixed(2)}%`;
}

function fmtMoney(v: number): string {
  return v.toLocaleString("en-IN", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
}

const _RiskAnalytics = memo(function RiskAnalytics() {
  const { data, loading } = useBacktestRisk();

  if (loading && !data.maxDrawdown) {
    return <Panel><div style={{ color: "#64748B", fontSize: 11, textAlign: "center", padding: 20 }}>Loading risk analytics...</div></Panel>;
  }

  const items = [
    { label: "Max Drawdown", value: fmtPct(data.maxDrawdown), color: data.maxDrawdown < 10 ? "#22C55E" : data.maxDrawdown < 20 ? "#F59E0B" : "#EF4444" },
    { label: "Avg Drawdown", value: fmtPct(data.averageDrawdown), color: data.averageDrawdown < 5 ? "#22C55E" : "#F59E0B" },
    { label: "DD Duration", value: data.drawdownDuration, color: "#94A3B8" },
    { label: "Risk Utilization", value: fmtPct(data.riskUtilization), color: data.riskUtilization < 60 ? "#22C55E" : "#F59E0B" },
    { label: "Exposure", value: fmtPct(data.exposure), color: data.exposure < 70 ? "#22C55E" : "#F59E0B" },
    { label: "Volatility", value: fmtPct(data.volatility), color: data.volatility < 20 ? "#22C55E" : "#EF4444" },
    { label: "Consecutive Wins", value: String(data.consecutiveWins), color: "#22C55E" },
    { label: "Consecutive Losses", value: String(data.consecutiveLosses), color: data.consecutiveLosses < 4 ? "#22C55E" : "#EF4444" },
    { label: "Capital at Risk", value: fmtMoney(data.capitalAtRisk), color: data.capitalAtRisk < 150000 ? "#22C55E" : "#F59E0B" },
  ];

  return (
    <Panel>
      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr 1fr", gap: 3 }}>
        {items.map((item) => (
          <div key={item.label} style={{ background: "#050A14", border: "1px solid #1E293B", borderRadius: 6, padding: "6px 8px" }}>
            <div style={{ color: "#64748B", fontSize: 7, fontWeight: 900, textTransform: "uppercase", letterSpacing: "0.06em" }}>{item.label}</div>
            <div style={{ color: item.color, fontSize: 11, fontWeight: 900, fontFamily: "'JetBrains Mono', monospace" }}>{item.value}</div>
          </div>
        ))}
      </div>
    </Panel>
  );
});

function Panel({ children }: { children: React.ReactNode }) {
  return (
    <div style={{ background: "#11151C", border: "1px solid #262F3D", borderRadius: 10, padding: "10px 12px", height: "100%", display: "flex", flexDirection: "column" }}>
      <div style={{ color: "#F8FAFC", fontSize: 10, fontWeight: 900, textTransform: "uppercase", letterSpacing: "0.08em", marginBottom: 6 }}>Risk Analytics</div>
      {children}
    </div>
  );
}

export default _RiskAnalytics;

