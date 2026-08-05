import { memo } from "react";
import { usePromotionQueue } from "../../hooks/usePromotionQueue";

const _PromotionQueuePanel = memo(function PromotionQueuePanel() {
  const { data, loading } = usePromotionQueue();

  if (loading && data.queue.length === 0) {
    return <Panel><div style={{ color: "#64748B", fontSize: 11, textAlign: "center", padding: 20 }}>Loading promotion queue...</div></Panel>;
  }

  return (
    <Panel>
      <div style={{ maxHeight: 320, overflowY: "auto" }}>
        <div style={{ display: "grid", gridTemplateColumns: "1fr 60px 60px 60px 50px 70px 80px", gap: 4, color: "#64748B", fontSize: 8, fontWeight: 900, textTransform: "uppercase", borderBottom: "1px solid #262F3D", paddingBottom: 4, marginBottom: 4 }}>
          <div>Pattern</div><div>Acc.</div><div>Conf.</div><div>Win Rate</div><div>Risk</div><div>Status</div><div>Approval</div>
        </div>
        {data.queue.map((item) => (
          <div key={item.pattern} style={{ display: "grid", gridTemplateColumns: "1fr 60px 60px 60px 50px 70px 80px", gap: 4, padding: "5px 0", borderBottom: "1px solid #1E293B", alignItems: "center", fontSize: 10, fontWeight: 700, fontFamily: "'JetBrains Mono', monospace", color: "#E2E8F0" }}>
            <div style={{ color: "#F8FAFC", fontSize: 10 }}>{item.pattern}</div>
            <div style={{ color: item.accuracy >= 85 ? "#22C55E" : "#F59E0B" }}>{item.accuracy.toFixed(0)}%</div>
            <div style={{ color: item.confidence >= 85 ? "#22C55E" : "#F59E0B" }}>{item.confidence.toFixed(0)}%</div>
            <div style={{ color: item.winRate >= 70 ? "#22C55E" : "#F59E0B" }}>{item.winRate.toFixed(0)}%</div>
            <div style={{ color: item.risk >= 20 ? "#EF4444" : item.risk >= 15 ? "#F59E0B" : "#22C55E" }}>{item.risk.toFixed(0)}</div>
            <div><StatusBadge status={item.promotionStatus} /></div>
            <div><ApprovalBadge status={item.approvalStatus} /></div>
          </div>
        ))}
      </div>
    </Panel>
  );
});

function StatusBadge({ status }: { status: string }) {
  const colors: Record<string, string> = { Ready: "#22C55E", Waiting: "#F59E0B", Rejected: "#EF4444", Promoted: "#3B82F6" };
  return <div style={{ color: colors[status] || "#94A3B8", fontSize: 9, fontWeight: 900 }}>{status}</div>;
}

function ApprovalBadge({ status }: { status: string }) {
  const colors: Record<string, string> = { Approved: "#22C55E", Pending: "#F59E0B", Review: "#3B82F6", Rejected: "#EF4444" };
  return <div style={{ color: colors[status] || "#94A3B8", fontSize: 9, fontWeight: 900 }}>{status}</div>;
}

function Panel({ children }: { children: React.ReactNode }) {
  return (
    <div style={{ background: "#11151C", border: "1px solid #262F3D", borderRadius: 10, padding: "10px 12px", height: "100%", display: "flex", flexDirection: "column" }}>
      <div style={{ color: "#F8FAFC", fontSize: 10, fontWeight: 900, textTransform: "uppercase", letterSpacing: "0.08em", marginBottom: 6 }}>Promotion Queue</div>
      {children}
    </div>
  );
}

export default _PromotionQueuePanel;
