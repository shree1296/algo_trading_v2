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

