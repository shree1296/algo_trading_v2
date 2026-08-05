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
