import { memo } from "react";
import { useModelAccuracy } from "../../hooks/useModelAccuracy";

function fmtPct(v: number): string {
  return `${v.toFixed(1)}%`;
}

const _ModelAccuracyPanel = memo(function ModelAccuracyPanel() {
  const { data, loading } = useModelAccuracy();

  if (loading && !data.overallAccuracy) {
    return <Panel><div style={{ color: "#64748B", fontSize: 11, textAlign: "center", padding: 20 }}>Loading model accuracy...</div></Panel>;
  }

  return (
    <Panel>
      {/* Summary grid */}
      <div style={{ display: "grid", gridTemplateColumns: "repeat(4, 1fr)", gap: 4, marginBottom: 8 }}>
        <Metric label="Overall" value={fmtPct(data.overallAccuracy)} color={data.overallAccuracy >= 90 ? "#22C55E" : "#F59E0B"} />
        <Metric label="7 Day" value={fmtPct(data.accuracy7Day)} color={data.accuracy7Day >= 90 ? "#22C55E" : "#F59E0B"} />
        <Metric label="30 Day" value={fmtPct(data.accuracy30Day)} color={data.accuracy30Day >= 90 ? "#22C55E" : "#F59E0B"} />
        <Metric label="Prediction" value={fmtPct(data.predictionAccuracy)} color={data.predictionAccuracy >= 90 ? "#22C55E" : "#F59E0B"} />
        <Metric label="Bull" value={fmtPct(data.bullAccuracy)} color="#22C55E" />
        <Metric label="Bear" value={fmtPct(data.bearAccuracy)} color="#EF4444" />
        <Metric label="Neutral" value={fmtPct(data.neutralAccuracy)} color="#94A3B8" />
        <Metric label="Execution" value={fmtPct(data.executionAccuracy)} color="#3B82F6" />
      </div>

      {/* Accuracy Trend */}
      {data.accuracyTrend.length > 0 && (
        <div style={{ marginTop: 4 }}>
          <div style={{ color: "#64748B", fontSize: 8, fontWeight: 900, textTransform: "uppercase", marginBottom: 4 }}>Accuracy Trend</div>
          <div style={{ display: "flex", gap: 4, overflow: "auto" }}>
            {data.accuracyTrend.map((pt) => (
              <div key={pt.date} style={{ background: "#050A14", border: "1px solid #1E293B", borderRadius: 4, padding: "3px 6px", textAlign: "center", minWidth: 50 }}>
                <div style={{ color: "#64748B", fontSize: 7, fontWeight: 600 }}>{pt.date.slice(5)}</div>
                <div style={{ color: "#22C55E", fontSize: 10, fontWeight: 900, fontFamily: "'JetBrains Mono', monospace" }}>{pt.accuracy.toFixed(1)}%</div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Version Comparison */}
      {data.versionComparison.length > 0 && (
        <div style={{ marginTop: 6 }}>
          <div style={{ color: "#64748B", fontSize: 8, fontWeight: 900, textTransform: "uppercase", marginBottom: 4 }}>Version History</div>
          <div style={{ display: "flex", gap: 4 }}>
            {data.versionComparison.map((v) => (
              <div key={v.version} style={{ background: "#050A14", border: "1px solid #1E293B", borderRadius: 4, padding: "3px 6px", textAlign: "center" }}>
                <div style={{ color: "#64748B", fontSize: 7, fontWeight: 600 }}>{v.version}</div>
                <div style={{ color: "#3B82F6", fontSize: 10, fontWeight: 900, fontFamily: "'JetBrains Mono', monospace" }}>{v.accuracy.toFixed(1)}%</div>
              </div>
            ))}
          </div>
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
      <div style={{ color: "#F8FAFC", fontSize: 10, fontWeight: 900, textTransform: "uppercase", letterSpacing: "0.08em", marginBottom: 6 }}>Model Accuracy</div>
      {children}
    </div>
  );
}

export default _ModelAccuracyPanel;
