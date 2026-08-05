import { memo } from "react";
import { useWebSocketStatus } from "../../hooks/useWebSocketStatus";

const _WebSocketStatusPanel = memo(function WebSocketStatusPanel() {
  const { data, loading } = useWebSocketStatus();

  if (loading && !data.connected) {
    return <Panel><div style={{ color: "#64748B", fontSize: 11, textAlign: "center", padding: 20 }}>Loading WebSocket status...</div></Panel>;
  }

  return (
    <Panel>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 8 }}>
        <div style={{ color: "#F8FAFC", fontSize: 10, fontWeight: 900, textTransform: "uppercase", letterSpacing: "0.08em" }}>WebSocket Status</div>
        <div style={{ display: "flex", gap: 4, alignItems: "center" }}>
          <span style={{ width: 8, height: 8, borderRadius: "50%", background: data.connected ? "#22C55E" : "#EF4444", animation: data.connected ? "pulse 1.5s infinite" : "none" }} />
          <span style={{ color: data.connected ? "#22C55E" : "#EF4444", fontSize: 9, fontWeight: 900, textTransform: "uppercase" }}>{data.connection}</span>
        </div>
      </div>

      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 4 }}>
        <Metric label="Provider" value={data.provider} color="#3B82F6" />
        <Metric label="Reconnects" value={String(data.reconnectCount)} color={data.reconnectCount > 5 ? "#EF4444" : "#F8FAFC"} />
        <Metric label="Messages/sec" value={String(data.messagesPerSec)} color={data.messagesPerSec > 0 ? "#22C55E" : "#64748B"} />
        <Metric label="Dropped" value={String(data.droppedMessages)} color={data.droppedMessages > 0 ? "#EF4444" : "#22C55E"} />
        <Metric label="Latency" value={data.latencyMs !== null ? `${data.latencyMs}ms` : "--"} color={data.latencyMs !== null && data.latencyMs < 100 ? "#22C55E" : "#F59E0B"} />
        <Metric label="Subscriptions" value={String(data.subscriptionCount)} color="#3B82F6" />
        <Metric label="Active Subs" value={String(data.activeSubscriptionCount)} color="#22C55E" />
        <Metric label="Heartbeat" value={data.heartbeat ? new Date(data.heartbeat).toLocaleTimeString() : "--"} color="#64748B" />
      </div>
    </Panel>
  );
});

function Metric({ label, value, color }: { label: string; value: string; color: string }) {
  return (
    <div style={{ background: "#050A14", border: "1px solid #1E293B", borderRadius: 6, padding: "5px 8px" }}>
      <div style={{ color: "#64748B", fontSize: 7, fontWeight: 900, textTransform: "uppercase", letterSpacing: "0.06em" }}>{label}</div>
      <div style={{ color, fontSize: 11, fontWeight: 900, fontFamily: "'JetBrains Mono', monospace" }}>{value}</div>
    </div>
  );
}

function Panel({ children }: { children: React.ReactNode }) {
  return (
    <div style={{ background: "#11151C", border: "1px solid #262F3D", borderRadius: 10, padding: "10px 12px", height: "100%", display: "flex", flexDirection: "column" }}>
      {children}
    </div>
  );
}

export default _WebSocketStatusPanel;
