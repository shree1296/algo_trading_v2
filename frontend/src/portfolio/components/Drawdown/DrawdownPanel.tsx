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
