import { memo } from "react";
import { useLearningSummary } from "../../hooks/useLearningSummary";

function fmtPct(v: number): string {
  return `${v.toFixed(1)}%`;
}

const _LearningKPIBar = memo(function LearningKPIBar() {
  const { data, loading } = useLearningSummary();

  const items = [
    { label: "Model", value: loading ? "--" : data.modelVersion || "---", color: "#3B82F6" },
    { label: "Accuracy", value: loading ? "--" : fmtPct(data.overallAccuracy), color: data.overallAccuracy >= 90 ? "#22C55E" : data.overallAccuracy >= 80 ? "#F59E0B" : "#EF4444" },
    { label: "Active Patterns", value: loading ? "--" : String(data.activePatterns), color: "#F8FAFC" },
    { label: "Pending", value: loading ? "--" : String(data.pendingPatterns), color: "#F59E0B" },
    { label: "Learning Q", value: loading ? "--" : String(data.learningQueue), color: "#3B82F6" },
    { label: "Promotion Q", value: loading ? "--" : String(data.promotionQueue), color: "#A855F7" },
    { label: "Confidence", value: loading ? "--" : fmtPct(data.confidenceScore), color: data.confidenceScore >= 85 ? "#22C55E" : data.confidenceScore >= 70 ? "#F59E0B" : "#EF4444" },
    { label: "Today", value: loading ? "--" : `+${data.todayImprovements}`, color: "#22C55E" },
  ];

  return (
    <div style={{ display: "grid", gridTemplateColumns: "repeat(8, 1fr)", gap: 6, padding: "8px 0" }}>
      {items.map((item) => (
        <div key={item.label} style={{ background: "#11151C", border: "1px solid #262F3D", borderRadius: 8, padding: "8px 10px", display: "flex", flexDirection: "column", gap: 2 }}>
          <div style={{ color: "#64748B", fontSize: 8, fontWeight: 900, textTransform: "uppercase", letterSpacing: "0.08em" }}>{item.label}</div>
          <div style={{ color: item.color, fontSize: 14, fontWeight: 900, lineHeight: 1.1, fontFamily: "'JetBrains Mono', monospace" }}>{item.value}</div>
        </div>
      ))}
    </div>
  );
});

export default _LearningKPIBar;
