import { memo } from "react";
import type { OpportunityDetail } from "../../types/opportunity";

interface Props {
  execution: OpportunityDetail["execution"];
}

const _ExecutionReadiness = memo(function ExecutionReadiness({ execution }: Props) {
  const statusItems = [
    { label: "Broker Ready", ok: execution.brokerReady },
    { label: "Risk Approved", ok: execution.riskApproved },
    { label: "Margin Available", ok: execution.marginAvailable },
  ];

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 6 }}>
      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr 1fr", gap: 6 }}>
        {statusItems.map((item) => (
          <div
            key={item.label}
            style={{
              display: "flex",
              flexDirection: "column",
              alignItems: "center",
              gap: 4,
              padding: "8px 6px",
              background: item.ok ? "#22C55E1A" : "#EF44441A",
              border: `1px solid ${item.ok ? "#22C55E33" : "#EF444433"}`,
              borderRadius: 8,
            }}
          >
            <div
              style={{
                width: 8,
                height: 8,
                borderRadius: "50%",
                background: item.ok ? "#22C55E" : "#EF4444",
              }}
            />
            <span style={{ color: item.ok ? "#22C55E" : "#EF4444", fontSize: 9, fontWeight: 900, textTransform: "uppercase" }}>
              {item.label}
            </span>
          </div>
        ))}
      </div>

      <div style={{ borderTop: "1px solid #1E293B", paddingTop: 6, marginTop: 4 }}>
        <Row label="Order Type" value={execution.orderType} />
        <Row label="Position Size" value={String(execution.positionSize)} />
        <Row label="Execution Status" value={execution.executionStatus} valueColor={execution.executionStatus === "Ready" ? "#22C55E" : execution.executionStatus === "Pending" ? "#F59E0B" : execution.executionStatus === "Failed" ? "#EF4444" : "#94A3B8"} />
      </div>
    </div>
  );
});

function Row({ label, value, valueColor }: { label: string; value: string; valueColor?: string }) {
  return (
    <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", padding: "2px 0", borderBottom: "1px solid #1E293B" }}>
      <span style={{ color: "#64748B", fontSize: 10, fontWeight: 700 }}>{label}</span>
      <span style={{ color: valueColor ?? "#E2E8F0", fontSize: 11, fontWeight: 900 }}>{value}</span>
    </div>
  );
}

export default _ExecutionReadiness;
