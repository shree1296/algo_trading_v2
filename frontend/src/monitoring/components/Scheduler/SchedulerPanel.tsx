import { memo, useState } from "react";
import { useScheduler } from "../../hooks/useScheduler";

function jobStatusColor(status: string): string {
  if (status === "running" || status === "healthy") return "#22C55E";
  if (status === "failed" || status === "error") return "#EF4444";
  if (status === "warning") return "#F59E0B";
  return "#64748B";
}

const _SchedulerPanel = memo(function SchedulerPanel() {
  const { data, loading } = useScheduler();
  const [filter, setFilter] = useState("");

  if (loading && data.jobs.length === 0) {
    return <Panel><div style={{ color: "#64748B", fontSize: 11, textAlign: "center", padding: 20 }}>Loading scheduler...</div></Panel>;
  }

  const filteredJobs = filter
    ? data.jobs.filter((j) => j.name.toLowerCase().includes(filter.toLowerCase()))
    : data.jobs;

  return (
    <Panel>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 8 }}>
        <div style={{ color: "#F8FAFC", fontSize: 10, fontWeight: 900, textTransform: "uppercase", letterSpacing: "0.08em" }}>Scheduler</div>
        <div style={{ display: "flex", gap: 4, alignItems: "center" }}>
          <span style={{ width: 8, height: 8, borderRadius: "50%", background: data.running ? "#22C55E" : "#64748B" }} />
          <span style={{ color: data.running ? "#22C55E" : "#64748B", fontSize: 9, fontWeight: 900 }}>{data.running ? "Running" : "Idle"}</span>
        </div>
      </div>

      <input
        placeholder="Search jobs..."
        value={filter}
        onChange={(e) => setFilter(e.target.value)}
        style={{ background: "#050A14", border: "1px solid #262F3D", borderRadius: 6, padding: "4px 8px", color: "#F8FAFC", fontSize: 10, fontWeight: 700, outline: "none", width: "100%", marginBottom: 6, fontFamily: "'JetBrains Mono', monospace" }}
      />

      {filteredJobs.length === 0 ? (
        <div style={{ color: "#64748B", fontSize: 10, textAlign: "center", padding: 10 }}>No jobs found</div>
      ) : (
        <div style={{ maxHeight: 200, overflowY: "auto" }}>
          <div style={{ display: "grid", gridTemplateColumns: "1.2fr 0.8fr 0.8fr 0.6fr 0.6fr 0.6fr", gap: 2, color: "#64748B", fontSize: 7, fontWeight: 900, textTransform: "uppercase", borderBottom: "1px solid #262F3D", paddingBottom: 4, marginBottom: 4 }}>
            <div>Job</div><div>Last Run</div><div>Next Run</div><div>Dur</div><div>Fails</div><div>Status</div>
          </div>
          {filteredJobs.map((job) => (
            <div key={job.name} style={{ display: "grid", gridTemplateColumns: "1.2fr 0.8fr 0.8fr 0.6fr 0.6fr 0.6fr", gap: 2, padding: "3px 0", borderBottom: "1px solid #1E293B", fontSize: 9, fontWeight: 700, fontFamily: "'JetBrains Mono', monospace", color: "#E2E8F0" }}>
              <div style={{ color: "#F8FAFC", overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>{job.name}</div>
              <div style={{ color: "#64748B" }}>{job.lastRun ? new Date(job.lastRun).toLocaleTimeString() : "--"}</div>
              <div style={{ color: "#64748B" }}>{job.nextRun ? new Date(job.nextRun).toLocaleTimeString() : "--"}</div>
              <div style={{ color: job.duration !== null && job.duration > 5000 ? "#EF4444" : "#94A3B8" }}>{job.duration !== null ? `${job.duration}ms` : "--"}</div>
              <div style={{ color: job.failures > 0 ? "#EF4444" : "#22C55E" }}>{String(job.failures)}</div>
              <div style={{ color: jobStatusColor(job.status) }}>{job.status}</div>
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

export default _SchedulerPanel;
