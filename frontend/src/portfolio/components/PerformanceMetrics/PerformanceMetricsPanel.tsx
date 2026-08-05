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
