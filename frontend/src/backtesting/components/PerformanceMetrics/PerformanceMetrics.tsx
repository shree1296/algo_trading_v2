import { memo } from "react";
import { useBacktestMetrics } from "../../hooks/useBacktestMetrics";

function fmtMoney(v: number): string {
  return v.toLocaleString("en-IN", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
}

const _PerformanceMetrics = memo(function PerformanceMetrics() {
  const { data, loading } = useBacktestMetrics();

  if (loading && !data.netProfit) {
    return <Panel><div style={{ color: "#64748B", fontSize: 11, textAlign: "center", padding: 20 }}>Loading metrics...</div></Panel>;
  }

  const groups = [
    { label: "Profitability", items: [
      { label: "Net Profit", value: fmtMoney(data.netProfit), color: data.netProfit >= 0 ? "#22C55E" : "#EF4444" },
      { label: "Gross Profit", value: fmtMoney(data.grossProfit), color: "#22C55E" },
      { label: "Gross Loss", value: fmtMoney(data.grossLoss), color: "#EF4444" },
      { label: "Win Rate", value: `${data.winRate.toFixed(1)}%`, color: data.winRate > 65 ? "#22C55E" : "#F59E0B" },
    ]},
    { label: "Trade Quality", items: [
      { label: "Avg Win", value: fmtMoney(data.averageWin), color: "#22C55E" },
      { label: "Avg Loss", value: fmtMoney(data.averageLoss), color: "#EF4444" },
      { label: "Largest Win", value: fmtMoney(data.largestWin), color: "#22C55E" },
      { label: "Largest Loss", value: fmtMoney(data.largestLoss), color: "#EF4444" },
    ]},
    { label: "Risk Adjusted", items: [
      { label: "Profit Factor", value: data.profitFactor.toFixed(2), color: data.profitFactor > 2 ? "#22C55E" : "#F59E0B" },
      { label: "Expectancy", value: fmtMoney(data.expectancy), color: data.expectancy > 0 ? "#22C55E" : "#EF4444" },
      { label: "Sharpe", value: data.sharpeRatio.toFixed(2), color: data.sharpeRatio > 2 ? "#22C55E" : "#F59E0B" },
      { label: "Sortino", value: data.sortinoRatio.toFixed(2), color: data.sortinoRatio > 2 ? "#22C55E" : "#F59E0B" },
    ]},
    { label: "Drawdown", items: [
      { label: "Recovery Factor", value: data.recoveryFactor.toFixed(2), color: data.recoveryFactor > 2 ? "#22C55E" : "#F59E0B" },
      { label: "Calmar", value: data.calmarRatio.toFixed(2), color: data.calmarRatio > 1.5 ? "#22C55E" : "#F59E0B" },
      { label: "Ulcer Index", value: data.ulcerIndex.toFixed(2), color: data.ulcerIndex < 5 ? "#22C55E" : "#EF4444" },
      { label: "Avg Hold", value: data.averageHoldingTime, color: "#94A3B8" },
    ]},
  ];

  return (
    <Panel>
      {groups.map((group) => (
        <div key={group.label} style={{ marginBottom: 10 }}>
          <div style={{ color: "#64748B", fontSize: 8, fontWeight: 900, textTransform: "uppercase", letterSpacing: "0.08em", marginBottom: 4 }}>{group.label}</div>
          <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 3 }}>
            {group.items.map((m) => (
              <div key={m.label} style={{ background: "#050A14", border: "1px solid #1E293B", borderRadius: 6, padding: "4px 8px" }}>
                <div style={{ color: "#64748B", fontSize: 7, fontWeight: 900, textTransform: "uppercase", letterSpacing: "0.06em" }}>{m.label}</div>
                <div style={{ color: m.color, fontSize: 10, fontWeight: 900, fontFamily: "'JetBrains Mono', monospace" }}>{m.value}</div>
              </div>
            ))}
          </div>
        </div>
      ))}
    </Panel>
  );
});

function Panel({ children }: { children: React.ReactNode }) {
  return (
    <div style={{ background: "#11151C", border: "1px solid #262F3D", borderRadius: 10, padding: "10px 12px", height: "100%", display: "flex", flexDirection: "column" }}>
      <div style={{ color: "#F8FAFC", fontSize: 10, fontWeight: 900, textTransform: "uppercase", letterSpacing: "0.08em", marginBottom: 6 }}>Performance Metrics</div>
      {children}
    </div>
  );
}

export default _PerformanceMetrics;

