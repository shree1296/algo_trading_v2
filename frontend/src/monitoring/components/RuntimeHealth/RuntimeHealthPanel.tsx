import { memo, useState } from "react";
import { useRuntimeHealth } from "../../hooks/useRuntimeHealth";

function serviceColor(healthy: string): string {
  if (healthy === "HEALTHY") return "#22C55E";
  if (healthy === "WAITING_FOR_MARKET") return "#F59E0B";
  if (healthy === "MISSING") return "#EF4444";
  return "#64748B";
}

const _RuntimeHealthPanel = memo(function RuntimeHealthPanel() {
  const { data, loading } = useRuntimeHealth();
  const [expanded, setExpanded] = useState(false);

  if (loading && !data.application.runningSince) {
    return <Panel><div style={{ color: "#64748B", fontSize: 11, textAlign: "center", padding: 20 }}>Loading runtime...</div></Panel>;
  }

  const app = data.application;
  const res = data.resources;

  return (
    <Panel>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 8 }}>
        <div style={{ color: "#F8FAFC", fontSize: 10, fontWeight: 900, textTransform: "uppercase", letterSpacing: "0.08em" }}>Runtime Health</div>
        <div style={{ display: "flex", gap: 4, alignItems: "center" }}>
          <span style={{ width: 8, height: 8, borderRadius: "50%", background: app.status === "healthy" ? "#22C55E" : "#EF4444" }} />
          <span style={{ color: app.status === "healthy" ? "#22C55E" : "#EF4444", fontSize: 9, fontWeight: 900, textTransform: "uppercase" }}>{app.status}</span>
        </div>
      </div>

      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 4, marginBottom: 8 }}>
        <Metric label="Version" value={app.version} color="#F8FAFC" />
        <Metric label="Mode" value={app.mode} color="#3B82F6" />
        <Metric label="Services" value={`${app.runningServiceCount}/${app.serviceCount}`} color={app.runningServiceCount === app.serviceCount ? "#22C55E" : "#F59E0B"} />
        <Metric label="Initialized" value={`${app.initializedServiceCount}`} color={app.initializedServiceCount > 0 ? "#22C55E" : "#64748B"} />
        <Metric label="CPU" value={`${res.cpuPercent.toFixed(1)}%`} color={res.cpuPercent < 80 ? "#22C55E" : "#EF4444"} />
        <Metric label="Memory" value={`${res.memoryUsageMb.toFixed(0)} MB`} color={res.memoryUsageMb < 500 ? "#22C55E" : "#F59E0B"} />
        <Metric label="Threads" value={String(res.threads)} color="#F8FAFC" />
        <Metric label="Connections" value={String(res.openConnections)} color="#3B82F6" />
      </div>

      <button
        onClick={() => setExpanded(!expanded)}
        style={{ background: "transparent", border: "1px solid #262F3D", borderRadius: 6, padding: "4px 10px", color: "#94A3B8", cursor: "pointer", fontSize: 8, fontWeight: 900, textTransform: "uppercase", width: "100%" }}
      >
        {expanded ? "Hide Service Details" : "Show Service Details"}
      </button>

      {expanded && (
        <div style={{ marginTop: 8, maxHeight: 200, overflowY: "auto" }}>
          {Object.entries(data.services).map(([name, svc]) => (
            <div key={name} style={{ display: "flex", justifyContent: "space-between", padding: "3px 0", borderBottom: "1px solid #1E293B", fontSize: 9, fontWeight: 700 }}>
              <span style={{ color: "#94A3B8" }}>{name}</span>
              <span style={{ display: "flex", gap: 6, alignItems: "center" }}>
                <span style={{ color: svc.running ? "#22C55E" : "#EF4444", fontSize: 8 }}>{svc.running ? "RUN" : "STOP"}</span>
                <span style={{ color: serviceColor(svc.healthy), fontSize: 8 }}>{svc.healthy}</span>
                {svc.lastError && <span style={{ color: "#EF4444", fontSize: 7, maxWidth: 120, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }} title={svc.lastError}>{svc.lastError}</span>}
              </span>
            </div>
          ))}
        </div>
      )}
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

export default _RuntimeHealthPanel;
