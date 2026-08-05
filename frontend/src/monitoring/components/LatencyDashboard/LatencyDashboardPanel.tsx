import { memo } from "react";
import { useLatencyMetrics } from "../../hooks/useLatencyMetrics";
import type { LatencyStats } from "../../types/latency";

const LATENCY_LABELS: { key: keyof LatencyStats; label: string }[] = [
  { key: "current", label: "Current" },
  { key: "avg", label: "Avg" },
  { key: "p95", label: "P95" },
  { key: "p99", label: "P99" },
  { key: "max", label: "Max" },
  { key: "min", label: "Min" },
];

const PIPELINE_STAGES = [
  { key: "feed" as const, label: "Feed" },
  { key: "analytics" as const, label: "Analytics" },
  { key: "scanner" as const, label: "Scanner" },
  { key: "probability" as const, label: "Probability" },
  { key: "signal" as const, label: "Signal" },
  { key: "execution" as const, label: "Execution" },
  { key: "dashboard" as const, label: "Dashboard" },
  { key: "total" as const, label: "Total Pipeline" },
];

function latencyColor(ms: number | null): string {
  if (ms === null) return "#64748B";
  if (ms < 50) return "#22C55E";
  if (ms < 200) return "#3B82F6";
  if (ms < 500) return "#F59E0B";
  return "#EF4444";
}

const _LatencyDashboardPanel = memo(function LatencyDashboardPanel() {
  const { data, loading } = useLatencyMetrics();

  if (loading && data.total.current === null) {
    return <Panel><div style={{ color: "#64748B", fontSize: 11, textAlign: "center", padding: 20 }}>Loading latency metrics...</div></Panel>;
  }

  return (
    <Panel>
      <div style={{ color: "#F8FAFC", fontSize: 10, fontWeight: 900, textTransform: "uppercase", letterSpacing: "0.08em", marginBottom: 8 }}>Latency Dashboard</div>

      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 4 }}>
        {PIPELINE_STAGES.map((stage) => {
          const stats = data[stage.key];
          const current = stats.current;
          return (
            <div key={stage.key} style={{ background: "#050A14", border: "1px solid #1E293B", borderRadius: 8, padding: "6px 8px" }}>
              <div style={{ color: "#64748B", fontSize: 7, fontWeight: 900, textTransform: "uppercase", marginBottom: 2 }}>{stage.label}</div>
              <div style={{ display: "flex", gap: 6, flexWrap: "wrap" }}>
                {LATENCY_LABELS.map((l) => {
                  const val = stats[l.key];
                  return (
                    <div key={l.key} style={{ display: "flex", flexDirection: "column", alignItems: "center" }}>
                      <span style={{ color: "#64748B", fontSize: 6, fontWeight: 900, textTransform: "uppercase" }}>{l.label}</span>
                      <span style={{ color: latencyColor(val), fontSize: 9, fontWeight: 900, fontFamily: "'JetBrains Mono', monospace" }}>
                        {val !== null ? `${val}ms` : "--"}
                      </span>
                    </div>
                  );
                })}
              </div>
            </div>
          );
        })}
      </div>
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

export default _LatencyDashboardPanel;
