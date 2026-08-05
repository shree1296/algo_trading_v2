import { memo } from "react";
import type { OpportunityDetail } from "../../types/opportunity";

interface Props {
  technical: OpportunityDetail["technical"];
}

const _TechnicalSnapshot = memo(function TechnicalSnapshot({ technical }: Props) {
  return (
    <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 4 }}>
      <Row label="Current Trend" value={technical.currentTrend} valueColor={technical.currentTrend === "Bullish" ? "#22C55E" : technical.currentTrend === "Bearish" ? "#EF4444" : "#94A3B8"} />
      <Row label="VWAP" value={technical.vwap.toFixed(2)} />
      <Row label="EMA Alignment" value={technical.emaAlignment} valueColor={technical.emaAlignment === "Bullish" ? "#22C55E" : technical.emaAlignment === "Bearish" ? "#EF4444" : "#94A3B8"} />
      <Row label="RSI" value={technical.rsi.toFixed(1)} valueColor={technical.rsi > 70 ? "#EF4444" : technical.rsi < 30 ? "#22C55E" : "#3B82F6"} />
      <Row label="ATR" value={technical.atr.toFixed(2)} />
      <Row label="IV Rank" value={`${technical.ivRank.toFixed(1)}%`} valueColor={technical.ivRank > 70 ? "#EF4444" : technical.ivRank < 30 ? "#22C55E" : "#3B82F6"} />
      <Row label="PCR" value={technical.pcr.toFixed(2)} />
      <Row label="Max Pain" value={technical.maxPain.toLocaleString()} />
      <Row label="OI Concentration" value={`${technical.oiConcentration.toFixed(1)}%`} style={{ gridColumn: "1 / -1" }} />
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

export default _TechnicalSnapshot;
