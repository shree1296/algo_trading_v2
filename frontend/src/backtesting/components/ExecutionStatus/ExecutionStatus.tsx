import { memo } from "react";
import { useBacktestExecution } from "../../hooks/useBacktestExecution";

const STATUS_COLORS: Record<string, string> = {
  Queued: "#F59E0B", Running: "#3B82F6", Completed: "#22C55E", Cancelled: "#EF4444", Failed: "#EF4444",
};

const _ExecutionStatus = memo(function ExecutionStatus({ runId }: { runId: string | null }) {
  const { data, loading } = useBacktestExecution(!!runId);

  if (!runId || (loading && !data.runId)) {
    return (
      <div style={{ background: "#11151C", border: "1px solid #262F3D", borderRadius: 10, padding: "10px 14px" }}>
        <div style={{ color: "#64748B", fontSize: 10, fontWeight: 600, textAlign: "center", padding: 10 }}>
          Run a backtest to see execution status
        </div>
      </div>
    );
  }

  return (
    <div style={{ background: "#11151C", border: "1px solid #262F3D", borderRadius: 10, padding: "10px 14px" }}>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 8 }}>
        <div style={{ color: "#F8FAFC", fontSize: 10, fontWeight: 900, textTransform: "uppercase", letterSpacing: "0.08em" }}>
          Backtest Execution
        </div>
        <div style={{
          background: `${STATUS_COLORS[data.status] || "#64748B"}20`, border: `1px solid ${STATUS_COLORS[data.status] || "#64748B"}`,
          borderRadius: 999, padding: "2px 10px", color: STATUS_COLORS[data.status] || "#64748B",
          fontSize: 9, fontWeight: 900, textTransform: "uppercase",
        }}>
          {data.status}
        </div>
      </div>

      {/* Progress bar */}
      <div style={{ background: "#050A14", borderRadius: 4, height: 8, overflow: "hidden", marginBottom: 8 }}>
        <div style={{ width: `${data.progress}%`, background: data.status === "Completed" ? "#22C55E" : "#3B82F6", height: "100%", borderRadius: 4, transition: "width 0.5s" }} />
      </div>

      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr 1fr", gap: 4 }}>
        <StatusMetric label="Progress" value={`${data.progress}%`} color="#60A5FA" />
        <StatusMetric label="Elapsed" value={data.elapsedTime || "--"} color="#F8FAFC" />
        <StatusMetric label="Remaining" value={data.remainingTime || "--"} color="#F59E0B" />
        <StatusMetric label="Trades" value={String(data.tradesProcessed)} color="#A855F7" />
        <StatusMetric label="Errors" value={String(data.errors?.length || 0)} color={data.errors?.length ? "#EF4444" : "#22C55E"} />
        <StatusMetric label="Warnings" value={String(data.warnings?.length || 0)} color={data.warnings?.length ? "#F59E0B" : "#64748B"} />
      </div>
    </div>
  );
});

function StatusMetric({ label, value, color }: { label: string; value: string; color: string }) {
  return (
    <div style={{ background: "#050A14", border: "1px solid #1E293B", borderRadius: 6, padding: "4px 8px" }}>
      <div style={{ color: "#64748B", fontSize: 7, fontWeight: 900, textTransform: "uppercase", letterSpacing: "0.06em" }}>{label}</div>
      <div style={{ color, fontSize: 11, fontWeight: 900, fontFamily: "'JetBrains Mono', monospace" }}>{value}</div>
    </div>
  );
}

export default _ExecutionStatus;

