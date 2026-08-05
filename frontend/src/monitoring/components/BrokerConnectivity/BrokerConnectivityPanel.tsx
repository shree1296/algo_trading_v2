import { memo } from "react";
import { useBrokerMonitoring } from "../../hooks/useBrokerStatus";

const _BrokerConnectivityPanel = memo(function BrokerConnectivityPanel() {
  const { data, loading } = useBrokerMonitoring();

  if (loading && !data.connected) {
    return <Panel><div style={{ color: "#64748B", fontSize: 11, textAlign: "center", padding: 20 }}>Loading broker status...</div></Panel>;
  }

  return (
    <Panel>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 8 }}>
        <div style={{ color: "#F8FAFC", fontSize: 10, fontWeight: 900, textTransform: "uppercase", letterSpacing: "0.08em" }}>Broker Connectivity</div>
        <div style={{ display: "flex", gap: 4, alignItems: "center" }}>
          <span style={{ width: 8, height: 8, borderRadius: "50%", background: data.connected ? "#22C55E" : "#EF4444" }} />
          <span style={{ color: data.connected ? "#22C55E" : "#EF4444", fontSize: 9, fontWeight: 900, textTransform: "uppercase" }}>{data.connected ? "Connected" : "Disconnected"}</span>
        </div>
      </div>

      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 4 }}>
        <Metric label="Broker" value={data.broker} color="#3B82F6" />
        <Metric label="Login" value={data.login} color={data.sessionValid ? "#22C55E" : "#EF4444"} />
        <Metric label="Session" value={data.sessionValid ? "Valid" : "Invalid"} color={data.sessionValid ? "#22C55E" : "#EF4444"} />
        <Metric label="Margin" value={`₹${data.margin.toLocaleString()}`} color="#F8FAFC" />
        <Metric label="Available" value={`₹${data.availableFunds.toLocaleString()}`} color="#22C55E" />
        <Metric label="Orders Today" value={String(data.ordersToday)} color="#3B82F6" />
        <Metric label="Rejected" value={String(data.rejectedOrders)} color={data.rejectedOrders > 0 ? "#EF4444" : "#22C55E"} />
        <Metric label="API Latency" value={data.apiLatencyMs !== null ? `${data.apiLatencyMs}ms` : "--"} color="#F59E0B" />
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

export default _BrokerConnectivityPanel;
