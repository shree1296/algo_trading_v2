import { memo } from "react";
import { useLearningQueue } from "../../hooks/useLearningQueue";

function Panel({ children }: { children: React.ReactNode }) {
  return (
    <div style={{ background: "#11151C", border: "1px solid #262F3D", borderRadius: 10, padding: "10px 12px", height: "100%", display: "flex", flexDirection: "column" }}>
      <div style={{ color: "#F8FAFC", fontSize: 10, fontWeight: 900, textTransform: "uppercase", letterSpacing: "0.08em", marginBottom: 6 }}>Learning Queue</div>
      {children}
    </div>
  );
}

const _LearningQueuePanel = memo(function LearningQueuePanel() {
  const { data, loading } = useLearningQueue();

  if (loading && data.queue.length === 0) {
    return <Panel><div style={{ color: "#64748B", fontSize: 11, textAlign: "center", padding: 20 }}>Loading learning queue...</div></Panel>;
  }

  return (
    <Panel>
      <div style={{ maxHeight: 320, overflowY: "auto" }}>
        <div style={{ display: "grid", gridTemplateColumns: "1fr 70px 70px 70px 70px", gap: 4, color: "#64748B", fontSize: 8, fontWeight: 900, textTransform: "uppercase", borderBottom: "1px solid #262F3D", paddingBottom: 4, marginBottom: 4 }}>
          <div>Pattern</div><div>Confidence</div><div>Progress</div><div>Est. Complete</div><div>Status</div>
        </div>
        {data.queue.map((item) => (
          <div key={item.pattern} style={{ display: "grid", gridTemplateColumns: "1fr 70px 70px 70px 70px", gap: 4, padding: "5px 0", borderBottom: "1px solid #1E293B", alignItems: "center" }}>
            <div style={{ color: "#F8FAFC", fontSize: 10, fontWeight: 700 }}>{item.pattern}</div>
            <div style={{ color: item.currentConfidence >= 80 ? "#22C55E" : item.currentConfidence >= 60 ? "#F59E0B" : "#EF4444", fontSize: 10, fontWeight: 900, fontFamily: "'JetBrains Mono', monospace" }}>{item.currentConfidence.toFixed(0)}%</div>
            <div style={{ display: "flex", alignItems: "center", gap: 4 }}>
              <div style={{ flex: 1, background: "#050A14", borderRadius: 4, height: 6, overflow: "hidden" }}>
                <div style={{ width: `${item.learningProgress}%`, background: item.learningProgress >= 80 ? "#22C55E" : item.learningProgress >= 50 ? "#F59E0B" : "#3B82F6", height: "100%", borderRadius: 4, transition: "width 0.3s" }} />
              </div>
              <span style={{ color: "#94A3B8", fontSize: 8, fontWeight: 700, fontFamily: "'JetBrains Mono', monospace" }}>{item.learningProgress.toFixed(0)}%</span>
            </div>
            <div style={{ color: "#64748B", fontSize: 9, fontWeight: 600 }}>{item.estimatedCompletion}</div>
            <div style={{ color: "#3B82F6", fontSize: 9, fontWeight: 700 }}>{item.currentStatus}</div>
          </div>
        ))}
      </div>
    </Panel>
  );
});

export default _LearningQueuePanel;
