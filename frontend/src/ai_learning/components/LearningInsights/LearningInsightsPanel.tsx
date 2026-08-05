import { memo } from "react";
import { useLearningInsights } from "../../hooks/useLearningInsights";

const _LearningInsightsPanel = memo(function LearningInsightsPanel() {
  const { data, loading } = useLearningInsights();

  if (loading && !data.summary) {
    return (
      <Panel>
        <div style={{ color: "#64748B", fontSize: 11, textAlign: "center", padding: 20 }}>Loading insights...</div>
      </Panel>
    );
  }

  return (
    <Panel>
      {/* Model Version */}
      <div style={{ display: "flex", alignItems: "center", gap: 8, marginBottom: 8 }}>
        <div style={{ color: "#3B82F6", fontSize: 14, fontWeight: 900, fontFamily: "'JetBrains Mono', monospace" }}>
          {data.modelVersion}
        </div>
        <div style={{
          background: "#22C55E20", border: "1px solid #22C55E", borderRadius: 999,
          padding: "2px 8px", color: "#22C55E", fontSize: 9, fontWeight: 900, textTransform: "uppercase",
        }}>
          {data.confidence >= 90 ? "High Confidence" : data.confidence >= 75 ? "Moderate" : "Low Confidence"}
        </div>
        <div style={{
          background: "#11151C", border: "1px solid #262F3D", borderRadius: 999,
          padding: "2px 8px", color: "#F59E0B", fontSize: 9, fontWeight: 900,
        }}>
          {data.confidence.toFixed(0)}%
        </div>
      </div>

      {/* Today's Learning */}
      {data.todayLearning && (
        <div style={{ background: "#050A14", border: "1px solid #1E293B", borderRadius: 8, padding: "8px 10px", marginBottom: 8 }}>
          <div style={{ color: "#22C55E", fontSize: 8, fontWeight: 900, textTransform: "uppercase", marginBottom: 4 }}>Today's Learning</div>
          <div style={{ color: "#CBD5E1", fontSize: 10, fontWeight: 700, lineHeight: 1.5 }}>{data.todayLearning}</div>
        </div>
      )}

      {/* Summary */}
      {data.summary && (
        <div style={{ background: "#050A14", border: "1px solid #1E293B", borderRadius: 8, padding: "8px 10px", marginBottom: 8 }}>
          <div style={{ color: "#3B82F6", fontSize: 8, fontWeight: 900, textTransform: "uppercase", marginBottom: 4 }}>Summary</div>
          <div style={{ color: "#CBD5E1", fontSize: 10, fontWeight: 600, lineHeight: 1.5 }}>{data.summary}</div>
        </div>
      )}

      {/* Recommendation */}
      {data.currentRecommendation && (
        <div style={{ marginBottom: 8 }}>
          <div style={{ color: "#64748B", fontSize: 8, fontWeight: 900, textTransform: "uppercase", marginBottom: 2 }}>Recommendation</div>
          <div style={{ color: "#F59E0B", fontSize: 11, fontWeight: 900 }}>{data.currentRecommendation}</div>
        </div>
      )}

      {/* Factors */}
      {data.factors.length > 0 && (
        <div>
          <div style={{ color: "#64748B", fontSize: 8, fontWeight: 900, textTransform: "uppercase", marginBottom: 4 }}>Key Factors</div>
          <div style={{ display: "flex", flexDirection: "column", gap: 3 }}>
            {data.factors.map((factor, i) => (
              <div key={i} style={{ display: "flex", gap: 4, alignItems: "flex-start" }}>
                <div style={{ color: "#60A5FA", fontSize: 8, marginTop: 2 }}>◆</div>
                <div style={{ color: "#94A3B8", fontSize: 9, fontWeight: 600 }}>{factor}</div>
              </div>
            ))}
          </div>
        </div>
      )}
    </Panel>
  );
});

function Panel({ children }: { children: React.ReactNode }) {
  return (
    <div style={{ background: "#11151C", border: "1px solid #262F3D", borderRadius: 10, padding: "12px 14px" }}>
      <div style={{ color: "#F8FAFC", fontSize: 10, fontWeight: 900, textTransform: "uppercase", letterSpacing: "0.08em", marginBottom: 8 }}>AI Learning Insights</div>
      {children}
    </div>
  );
}

export default _LearningInsightsPanel;
