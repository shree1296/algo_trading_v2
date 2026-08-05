import { memo, useState } from "react";
import { useDebugEndpoints } from "../../hooks/useDebugEndpoints";

function endpointColor(status: string): string {
  if (status === "ok" || status === "healthy") return "#22C55E";
  if (status === "warning" || status === "degraded") return "#F59E0B";
  if (status === "error" || status === "critical") return "#EF4444";
  return "#64748B";
}

const DEBUG_ICONS: Record<string, string> = {
  "Runtime Debug": "⚡", "Pipeline Debug": "🔗", "Analytics Debug": "📊", "Database Debug": "🗄️",
  "Orders Debug": "📋", "Event Bus Debug": "📨", "Learning Debug": "🧠", "Broker Debug": "🏦",
};

const _DebugEndpointsPanel = memo(function DebugEndpointsPanel() {
  const { data, loading } = useDebugEndpoints();
  const [selected, setSelected] = useState<string | null>(null);

  if (loading && data.endpoints.length === 0) {
    return <Panel><div style={{ color: "#64748B", fontSize: 11, textAlign: "center", padding: 20 }}>Loading debug endpoints...</div></Panel>;
  }

  const selectedEp = data.endpoints.find((ep) => ep.name === selected);

  return (
    <Panel>
      <div style={{ color: "#F8FAFC", fontSize: 10, fontWeight: 900, textTransform: "uppercase", letterSpacing: "0.08em", marginBottom: 8 }}>Debug Endpoints</div>

      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 4 }}>
        {data.endpoints.map((ep) => (
          <button
            key={ep.name}
            onClick={() => setSelected(selected === ep.name ? null : ep.name)}
            style={{
              background: selected === ep.name ? "#1E293B" : "#050A14",
              border: selected === ep.name ? "1px solid #3B82F6" : "1px solid #1E293B",
              borderRadius: 8, padding: "8px 10px", cursor: "pointer", textAlign: "left", display: "flex", flexDirection: "column", gap: 2,
            }}
          >
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
              <span style={{ fontSize: 10, color: "#F8FAFC", fontWeight: 900 }}>
                {DEBUG_ICONS[ep.name] || "🔍"} {ep.name}
              </span>
              <span style={{ width: 8, height: 8, borderRadius: "50%", background: endpointColor(ep.status), flexShrink: 0 }} />
            </div>
            <div style={{ color: "#64748B", fontSize: 8, fontWeight: 700, fontFamily: "'JetBrains Mono', monospace", overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>
              {ep.endpoint}
            </div>
            <div style={{ display: "flex", gap: 8, fontSize: 8, color: "#64748B" }}>
              <span>{ep.status}</span>
              {ep.responseTimeMs !== null && <span>{ep.responseTimeMs}ms</span>}
            </div>
          </button>
        ))}
      </div>

      {selectedEp && (
        <div style={{ marginTop: 8, background: "#050A14", border: "1px solid #1E293B", borderRadius: 8, padding: "8px 10px" }}>
          <div style={{ color: "#F8FAFC", fontSize: 10, fontWeight: 900, marginBottom: 4 }}>{selectedEp.name}</div>
          <div style={{ color: "#64748B", fontSize: 9, fontWeight: 700, fontFamily: "'JetBrains Mono', monospace" }}>Endpoint: {selectedEp.endpoint}</div>
          <div style={{ color: endpointColor(selectedEp.status), fontSize: 9, fontWeight: 700 }}>Status: {selectedEp.status}</div>
          {selectedEp.responseTimeMs !== null && <div style={{ color: "#F59E0B", fontSize: 9, fontWeight: 700 }}>Response: {selectedEp.responseTimeMs}ms</div>}
          {selectedEp.lastUpdated && <div style={{ color: "#64748B", fontSize: 8, fontWeight: 700 }}>Last: {new Date(selectedEp.lastUpdated).toLocaleTimeString()}</div>}
        </div>
      )}
    </Panel>
  );
});

function Panel({ children }: { children: React.ReactNode }) {
  return (
    <div style={{ background: "#11151C", border: "1px solid #262F3D", borderRadius: 10, padding: "10px 12px", height: "100%", display: "flex", flexDirection: "column" }}>
      {children}
    </div>
  );
}

export default _DebugEndpointsPanel;
