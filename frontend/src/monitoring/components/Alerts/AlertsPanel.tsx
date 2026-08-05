import { memo, useState } from "react";
import { useSystemAlerts } from "../../hooks/useSystemAlerts";

function severityColor(severity: string): string {
  if (severity === "critical") return "#EF4444";
  if (severity === "warning") return "#F59E0B";
  if (severity === "info") return "#3B82F6";
  return "#64748B";
}

const _AlertsPanel = memo(function AlertsPanel() {
  const { data, loading } = useSystemAlerts();
  const [severityFilter, setSeverityFilter] = useState<string>("");

  if (loading && data.alerts.length === 0) {
    return <Panel><div style={{ color: "#64748B", fontSize: 11, textAlign: "center", padding: 20 }}>Loading alerts...</div></Panel>;
  }

  const filteredAlerts = severityFilter
    ? data.alerts.filter((a) => a.severity === severityFilter)
    : data.alerts;

  return (
    <Panel>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 8 }}>
        <div style={{ color: "#F8FAFC", fontSize: 10, fontWeight: 900, textTransform: "uppercase", letterSpacing: "0.08em" }}>Alerts</div>
        <div style={{ display: "flex", gap: 8 }}>
          <span style={{ color: "#EF4444", fontSize: 8, fontWeight: 700 }}>{data.critical} Critical</span>
          <span style={{ color: "#F59E0B", fontSize: 8, fontWeight: 700 }}>{data.warnings} Warnings</span>
        </div>
      </div>

      {/* Severity filter */}
      <div style={{ display: "flex", gap: 4, marginBottom: 6 }}>
        {["", "critical", "warning", "info"].map((sev) => (
          <button
            key={sev}
            onClick={() => setSeverityFilter(sev)}
            style={{
              background: severityFilter === sev ? "#1E293B" : "transparent",
              border: severityFilter === sev ? "1px solid #3B82F6" : "1px solid #262F3D",
              color: severityFilter === sev ? "#60A5FA" : "#94A3B8",
              borderRadius: 4, padding: "2px 8px", cursor: "pointer", fontSize: 8, fontWeight: 700, textTransform: "uppercase",
            }}
          >
            {sev || "All"}
          </button>
        ))}
      </div>

      {filteredAlerts.length === 0 ? (
        <div style={{ color: "#64748B", fontSize: 10, textAlign: "center", padding: 20 }}>
          {data.alerts.length === 0 ? "No alerts — platform is healthy" : "No matching alerts"}
        </div>
      ) : (
        <div style={{ maxHeight: 200, overflowY: "auto" }}>
          {filteredAlerts.map((alert) => (
            <div
              key={alert.id}
              style={{
                display: "flex", gap: 8, padding: "5px 8px", borderBottom: "1px solid #1E293B",
                background: alert.severity === "critical" ? "#EF444410" : alert.severity === "warning" ? "#F59E0B10" : "transparent",
                borderRadius: 4, marginBottom: 2,
              }}
            >
              <div style={{ width: 8, height: 8, borderRadius: "50%", background: severityColor(alert.severity), marginTop: 3, flexShrink: 0 }} />
              <div style={{ flex: 1, minWidth: 0 }}>
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                  <span style={{ color: "#F8FAFC", fontSize: 9, fontWeight: 900, textTransform: "uppercase" }}>{alert.component}</span>
                  <span style={{ color: severityColor(alert.severity), fontSize: 8, fontWeight: 900, textTransform: "uppercase" }}>{alert.severity}</span>
                </div>
                <div style={{ color: "#CBD5E1", fontSize: 9, fontWeight: 600, lineHeight: 1.3 }}>{alert.message}</div>
                <div style={{ color: "#64748B", fontSize: 8, fontWeight: 700, fontFamily: "'JetBrains Mono', monospace" }}>
                  {alert.timestamp ? new Date(alert.timestamp).toLocaleString() : ""}
                  {alert.acknowledged ? " • Acknowledged" : ""}
                  {alert.resolved ? " • Resolved" : ""}
                </div>
              </div>
            </div>
          ))}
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

export default _AlertsPanel;
