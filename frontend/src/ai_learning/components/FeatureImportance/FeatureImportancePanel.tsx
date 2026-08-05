import { memo } from "react";
import { useFeatureImportance } from "../../hooks/useFeatureImportance";

function Panel({ children }: { children: React.ReactNode }) {
  return (
    <div style={{ background: "#11151C", border: "1px solid #262F3D", borderRadius: 10, padding: "10px 12px" }}>
      <div style={{ color: "#F8FAFC", fontSize: 10, fontWeight: 900, textTransform: "uppercase", letterSpacing: "0.08em", marginBottom: 6 }}>Feature Importance</div>
      {children}
    </div>
  );
}

const _FeatureImportancePanel = memo(function FeatureImportancePanel() {
  const { data, loading } = useFeatureImportance();

  if (loading && data.features.length === 0) {
    return <Panel><div style={{ color: "#64748B", fontSize: 11, textAlign: "center", padding: 20 }}>Loading feature importance...</div></Panel>;
  }

  // Sort by importance descending
  const sorted = [...data.features].sort((a, b) => b.importance - a.importance);
  const maxImportance = sorted.length > 0 ? sorted[0].importance : 1;

  return (
    <Panel>
      <div>
        {sorted.map((f) => (
          <div key={f.feature} style={{ marginBottom: 5 }}>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 2 }}>
              <div style={{ color: "#F8FAFC", fontSize: 10, fontWeight: 700 }}>{f.feature}</div>
              <div style={{ display: "flex", gap: 8, alignItems: "center" }}>
                <span style={{ color: "#60A5FA", fontSize: 10, fontWeight: 900, fontFamily: "'JetBrains Mono', monospace" }}>{f.importance.toFixed(0)}%</span>
                <span style={{ color: f.direction === "Positive" ? "#22C55E" : f.direction === "Negative" ? "#EF4444" : "#94A3B8", fontSize: 8, fontWeight: 900 }}>{f.direction}</span>
                <span style={{ color: f.trend === "Rising" ? "#22C55E" : f.trend === "Falling" ? "#EF4444" : "#94A3B8", fontSize: 8, fontWeight: 900 }}>{f.trend}</span>
              </div>
            </div>
            {/* Progress bar */}
            <div style={{ background: "#050A14", borderRadius: 4, height: 8, overflow: "hidden" }}>
              <div style={{ width: `${(f.importance / maxImportance) * 100}%`, background: "#3B82F6", height: "100%", borderRadius: 4, transition: "width 0.3s" }} />
            </div>
          </div>
        ))}
      </div>
    </Panel>
  );
});

export default _FeatureImportancePanel;
