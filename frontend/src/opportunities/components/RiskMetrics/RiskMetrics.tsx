import { memo } from "react";
import type { OpportunityDetail } from "../../types/opportunity";

interface Props {
  risk: OpportunityDetail["risk"];
}

function fmtMoney(v: number | null | undefined): string {
  if (v == null || !isFinite(v)) return "--";
  return `₹${v.toLocaleString("en-IN", { maximumFractionDigits: 2 })}`;
}

const _RiskMetrics = memo(function RiskMetrics({ risk }: Props) {
  return (
    <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 4 }}>
      <Row label="Entry" value={fmtMoney(risk.entry)} />
      <Row label="Stop Loss" value={fmtMoney(risk.stopLoss)} valueColor="#EF4444" />
      <Row label="Target 1" value={fmtMoney(risk.target1)} valueColor="#22C55E" />
      <Row label="Target 2" value={fmtMoney(risk.target2)} valueColor="#22C55E" />
      <Row label="Target 3" value={fmtMoney(risk.target3)} valueColor="#22C55E" />
      <Row label="Risk" value={fmtMoney(risk.risk)} valueColor="#EF4444" />
      <Row label="Reward" value={fmtMoney(risk.reward)} valueColor="#22C55E" />
      <Row label="Reward/Risk" value={risk.rewardRisk.toFixed(2)} valueColor={risk.rewardRisk >= 3 ? "#22C55E" : risk.rewardRisk >= 2 ? "#F59E0B" : "#EF4444"} />
      <Row label="Kelly %" value={`${risk.kellyPercent.toFixed(1)}%`} />
      <Row label="Suggested Capital" value={fmtMoney(risk.suggestedCapital)} />
      <Row label="Holding Time" value={risk.holdingTime} style={{ gridColumn: "1 / -1" }} />
    </div>
  );
});

function Row({ label, value, valueColor, style }: { label: string; value: string; valueColor?: string; style?: React.CSSProperties }) {
  return (
    <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", padding: "2px 0", borderBottom: "1px solid #1E293B", ...style }}>
      <span style={{ color: "#64748B", fontSize: 10, fontWeight: 700 }}>{label}</span>
      <span style={{ color: valueColor ?? "#E2E8F0", fontSize: 11, fontWeight: 900 }}>{value}</span>
    </div>
  );
}

export default _RiskMetrics;
