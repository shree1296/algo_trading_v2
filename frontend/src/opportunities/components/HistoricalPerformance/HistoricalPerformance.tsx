import { memo } from "react";
import type { OpportunityDetail } from "../../types/opportunity";

interface Props {
  history: OpportunityDetail["history"];
}

function fmtMoney(v: number | null | undefined): string {
  if (v == null || !isFinite(v)) return "--";
  return `₹${v.toLocaleString("en-IN", { maximumFractionDigits: 2 })}`;
}

function fmtPct(v: number | null | undefined): string {
  if (v == null || !isFinite(v)) return "--";
  return `${v.toFixed(1)}%`;
}

const _HistoricalPerformance = memo(function HistoricalPerformance({ history }: Props) {
  return (
    <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 4 }}>
      <Row label="Past Similar Setups" value={String(history.pastSimilarSetups)} />
      <Row label="Win Rate" value={fmtPct(history.winRate)} valueColor={history.winRate >= 70 ? "#22C55E" : history.winRate >= 50 ? "#F59E0B" : "#EF4444"} />
      <Row label="Average Win" value={fmtMoney(history.averageWin)} valueColor="#22C55E" />
      <Row label="Average Loss" value={fmtMoney(history.averageLoss)} valueColor="#EF4444" />
      <Row label="Max Drawdown" value={fmtPct(history.maxDrawdown)} valueColor="#EF4444" />
      <Row label="Profit Factor" value={history.profitFactor.toFixed(2)} valueColor={history.profitFactor >= 2 ? "#22C55E" : history.profitFactor >= 1.5 ? "#F59E0B" : "#EF4444"} />
      <Row label="Sharpe" value={history.sharpe.toFixed(2)} valueColor={history.sharpe >= 2 ? "#22C55E" : history.sharpe >= 1 ? "#F59E0B" : "#EF4444"} />
      <Row label="Number of Trades" value={String(history.numberOfTrades)} />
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

export default _HistoricalPerformance;
