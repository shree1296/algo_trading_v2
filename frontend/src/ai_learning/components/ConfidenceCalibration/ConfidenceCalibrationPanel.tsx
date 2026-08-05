import { memo } from "react";
import { useConfidenceCalibration } from "../../hooks/useConfidenceCalibration";

const _ConfidenceCalibrationPanel = memo(function ConfidenceCalibrationPanel() {
  const { data, loading } = useConfidenceCalibration();

  if (loading && data.calibration.length === 0) {
    return <Panel><div style={{ color: "#64748B", fontSize: 11, textAlign: "center", padding: 20 }}>Loading calibration...</div></Panel>;
  }

  return (
    <Panel>
      {/* Summary metrics */}
      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr 1fr", gap: 4, marginBottom: 8 }}>
        <Metric label="Cal. Error" value={`${data.overallCalibrationError.toFixed(1)}%`} color={data.overallCalibrationError <= 3 ? "#22C55E" : data.overallCalibrationError <= 5 ? "#F59E0B" : "#EF4444"} />
        <Metric label="Overconfidence" value={`${data.overconfidenceBias.toFixed(1)}%`} color={data.overconfidenceBias <= 3 ? "#22C55E" : "#EF4444"} />
        <Metric label="Underconfidence" value={`${data.underconfidenceBias.toFixed(1)}%`} color={data.underconfidenceBias <= 3 ? "#22C55E" : "#F59E0B"} />
      </div>

      {/* Calibration table */}
      <div style={{ maxHeight: 200, overflowY: "auto" }}>
        <div style={{ display: "grid", gridTemplateColumns: "1fr 80px 80px 90px", gap: 4, color: "#64748B", fontSize: 8, fontWeight: 900, textTransform: "uppercase", borderBottom: "1px solid #262F3D", paddingBottom: 4, marginBottom: 4 }}>
          <div>Predicted</div><div>Actual</div><div>Error</div><div>Assessment</div>
        </div>
        {data.calibration.map((c, i) => (
          <div key={i} style={{ display: "grid", gridTemplateColumns: "1fr 80px 80px 90px", gap: 4, padding: "3px 0", borderBottom: "1px solid #1E293B", fontSize: 10, fontWeight: 700, fontFamily: "'JetBrains Mono', monospace", color: "#E2E8F0", alignItems: "center" }}>
            <div style={{ color: "#F8FAFC" }}>{c.predictedConfidence}%</div>
            <div style={{ color: c.actualSuccess >= c.predictedConfidence ? "#22C55E" : "#EF4444" }}>{c.actualSuccess.toFixed(1)}%</div>
            <div style={{ color: Math.abs(c.calibrationError) <= 2 ? "#22C55E" : Math.abs(c.calibrationError) <= 5 ? "#F59E0B" : "#EF4444" }}>
              {c.calibrationError >= 0 ? "+" : ""}{c.calibrationError.toFixed(1)}%
            </div>
            <div style={{ color: c.overconfidence ? "#EF4444" : c.underconfidence ? "#F59E0B" : "#22C55E", fontSize: 9 }}>
              {c.overconfidence ? "Overconfident" : c.underconfidence ? "Underconfident" : "Excellent"}
            </div>
          </div>
        ))}
      </div>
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
    <div style={{ background: "#11151C", border: "1px solid #262F3D", borderRadius: 10, padding: "10px 12px" }}>
      <div style={{ color: "#F8FAFC", fontSize: 10, fontWeight: 900, textTransform: "uppercase", letterSpacing: "0.08em", marginBottom: 6 }}>Confidence Calibration</div>
      {children}
    </div>
  );
}

export default _ConfidenceCalibrationPanel;
