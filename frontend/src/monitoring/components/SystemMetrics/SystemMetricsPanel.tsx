import { memo } from "react";
import { useSystemMetrics } from "../../hooks/useSystemMetrics";

function statusColor(status: string): string {
  if (status === "healthy") return "#22C55E";
  if (status === "warning") return "#F59E0B";
  if (status === "critical") return "#EF4444";
  return "#64748B";
}

const _SystemMetricsPanel = memo(function SystemMetricsPanel() {
  const { data, loading } = useSystemMetrics();

  if (loading && data.cpu.percent === 0) {
    return <Panel><div style={{ color: "#64748B", fontSize: 11, textAlign: "center", padding: 20 }}>Loading metrics...</div></Panel>;
  }

  return (
    <Panel>
      <div style={{ color: "#F8FAFC", fontSize: 10, fontWeight: 900, textTransform: "uppercase", letterSpacing: "0.08em", marginBottom: 8 }}>System Metrics</div>

      {/* CPU */}
      <div style={{ marginBottom: 8 }}>
        <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 2 }}>
          <span style={{ color: "#64748B", fontSize: 8, fontWeight: 900, textTransform: "uppercase" }}>CPU</span>
          <span style={{ color: statusColor(data.cpu.status), fontSize: 10, fontWeight: 900, fontFamily: "'JetBrains Mono', monospace" }}>{data.cpu.percent}%</span>
        </div>
        <div style={{ background: "#050A14", borderRadius: 4, height: 6, overflow: "hidden" }}>
          <div style={{ width: `${Math.min(data.cpu.percent, 100)}%`, background: statusColor(data.cpu.status), height: "100%", borderRadius: 4, transition: "width 0.5s" }} />
        </div>
      </div>

      {/* Memory */}
      <div style={{ marginBottom: 8 }}>
        <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 2 }}>
          <span style={{ color: "#64748B", fontSize: 8, fontWeight: 900, textTransform: "uppercase" }}>Memory</span>
          <span style={{ color: statusColor(data.memory.status), fontSize: 10, fontWeight: 900, fontFamily: "'JetBrains Mono', monospace" }}>{data.memory.percent}% ({data.memory.usedGb.toFixed(1)}/{data.memory.totalGb.toFixed(1)} GB)</span>
        </div>
        <div style={{ background: "#050A14", borderRadius: 4, height: 6, overflow: "hidden" }}>
          <div style={{ width: `${Math.min(data.memory.percent, 100)}%`, background: statusColor(data.memory.status), height: "100%", borderRadius: 4, transition: "width 0.5s" }} />
        </div>
      </div>

      {/* Disk */}
      <div style={{ marginBottom: 8 }}>
        <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 2 }}>
          <span style={{ color: "#64748B", fontSize: 8, fontWeight: 900, textTransform: "uppercase" }}>Disk</span>
          <span style={{ color: statusColor(data.disk.status), fontSize: 10, fontWeight: 900, fontFamily: "'JetBrains Mono', monospace" }}>{data.disk.percent}% ({data.disk.usedGb.toFixed(1)}/{data.disk.totalGb.toFixed(1)} GB)</span>
        </div>
        <div style={{ background: "#050A14", borderRadius: 4, height: 6, overflow: "hidden" }}>
          <div style={{ width: `${Math.min(data.disk.percent, 100)}%`, background: statusColor(data.disk.status), height: "100%", borderRadius: 4, transition: "width 0.5s" }} />
        </div>
      </div>

      {/* Network & Process */}
      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 4 }}>
        <Metric label="Threads" value={String(data.process.threads)} color="#F8FAFC" />
        <Metric label="Open Files" value={String(data.process.openFiles)} color="#3B82F6" />
        <Metric label="Quotes" value={String(data.process.quoteCount)} color={data.process.quoteCount > 0 ? "#22C55E" : "#64748B"} />
        <Metric label="DB" value={data.database.status} color={statusColor(data.database.status)} />
        <Metric label="Cache" value={data.cache.status} color={statusColor(data.cache.status)} />
        <Metric label="Queue" value={data.queue.status} color={statusColor(data.queue.status)} />
      </div>
    </Panel>
  );
});

function Metric({ label, value, color }: { label: string; value: string; color: string }) {
  return (
    <div style={{ background: "#050A14", border: "1px solid #1E293B", borderRadius: 6, padding: "4px 8px" }}>
      <div style={{ color: "#64748B", fontSize: 7, fontWeight: 900, textTransform: "uppercase", letterSpacing: "0.06em" }}>{label}</div>
      <div style={{ color, fontSize: 10, fontWeight: 900, fontFamily: "'JetBrains Mono', monospace" }}>{value}</div>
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

export default _SystemMetricsPanel;
