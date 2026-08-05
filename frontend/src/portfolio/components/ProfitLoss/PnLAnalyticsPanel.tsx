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
