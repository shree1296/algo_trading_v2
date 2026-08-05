import { memo } from "react";
import { usePCRMaxPain } from "../../hooks/usePCRMaxPain";

const _PCRMaxPainPanel = memo(function PCRMaxPainPanel() {
  const { data, loading } = usePCRMaxPain();

  if (loading && !data.pcr) {
    return <Panel><div style={{ color: "#64748B", fontSize: 11, textAlign: "center", padding: 20 }}>Loading PCR & Max Pain...</div></Panel>;
  }

  return (
    <Panel>
      {/* PCR */}
      <div style={{ marginBottom: 10 }}>
        <div style={{ color: "#3B82F6", fontSize: 9, fontWeight: 900, textTransform: "uppercase", letterSpacing: "0.08em", marginBottom: 4 }}>PCR</div>
        <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 4 }}>
          <Metric label="Current" value={data.pcr.toFixed(2)} color={data.pcr > 1 ? "#22C55E" : data.pcr < 0.8 ? "#EF4444" : "#F59E0B"} />
          <Metric label="Trend" value={data.pcrTrend} color={data.pcrTrend === "Rising" ? "#22C55E" : data.pcrTrend === "Falling" ? "#EF4444" : "#94A3B8"} />
          <Metric label="Change" value={data.pcrChange.toFixed(3)} color={data.pcrChange > 0 ? "#22C55E" : "#EF4444"} />
          <Metric label="Signal" value={data.pcrSignal} color={data.pcrSignal === "Bullish" ? "#22C55E" : data.pcrSignal === "Bearish" ? "#EF4444" : "#94A3B8"} />
        </div>
      </div>

      {/* Max Pain */}
      <div>
        <div style={{ color: "#A855F7", fontSize: 9, fontWeight: 900, textTransform: "uppercase", letterSpacing: "0.08em", marginBottom: 4 }}>Max Pain</div>
        <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 4 }}>
          <Metric label="Current" value={data.maxPain.toLocaleString()} color="#F8FAFC" />
          <Metric label="Previous" value={data.maxPainPrevious.toLocaleString()} color="#94A3B8" />
          <Metric label="Distance" value={data.maxPainDistance.toFixed(0)} color="#F59E0B" />
          <Metric label="Movement" value={data.maxPainMovement} color={data.maxPainMovement === "Higher" ? "#22C55E" : data.maxPainMovement === "Lower" ? "#EF4444" : "#94A3B8"} />
        </div>
      </div>

      {/* Interpretation */}
      {data.interpretation && (
        <div style={{ marginTop: 8, background: "#050A14", border: "1px solid #1E293B", borderRadius: 8, padding: "8px 10px", color: "#94A3B8", fontSize: 10, fontWeight: 600, lineHeight: 1.4 }}>
          {data.interpretation}
        </div>
      )}
    </Panel>
  );
});

function Metric({ label, value, color }: { label: string; value: string; color: string }) {
  return (
    <div style={{ background: "#050A14", border: "1px solid #1E293B", borderRadius: 6, padding: "5px 8px" }}>
      <div style={{ color: "#64748B", fontSize: 8, fontWeight: 900, textTransform: "uppercase", letterSpacing: "0.04em" }}>{label}</div>
      <div style={{ color, fontSize: 11, fontWeight: 900, fontFamily: "'JetBrains Mono', monospace" }}>{value}</div>
    </div>
  );
}

function Panel({ children }: { children: React.ReactNode }) {
  return (
    <div style={{ background: "#11151C", border: "1px solid #262F3D", borderRadius: 10, padding: "10px 12px", height: "100%", display: "flex", flexDirection: "column" }}>
      <div style={{ color: "#F8FAFC", fontSize: 10, fontWeight: 900, textTransform: "uppercase", letterSpacing: "0.08em", marginBottom: 8 }}>PCR & Max Pain</div>
      {children}
    </div>
  );
}

export default _PCRMaxPainPanel;
