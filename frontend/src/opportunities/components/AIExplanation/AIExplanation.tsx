import { memo } from "react";
import type { OpportunityDetail } from "../../types/opportunity";

interface Props {
  explanation: OpportunityDetail["aiExplanation"];
}

const _AIExplanation = memo(function AIExplanation({ explanation }: Props) {
  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 6 }}>
      <Row label="Market Regime" value={explanation.marketRegime} valueColor={explanation.marketRegime === "Trending" ? "#22C55E" : explanation.marketRegime === "Volatile" ? "#F59E0B" : "#3B82F6"} />
      <Row label="Pattern" value={explanation.pattern} />
      <Row label="Flow" value={explanation.flow} valueColor={explanation.flow === "Positive" ? "#22C55E" : explanation.flow === "Negative" ? "#EF4444" : "#94A3B8"} />
      <Row label="Gamma" value={explanation.gamma} />
      <Row label="OI Shift" value={explanation.oiShift} valueColor={explanation.oiShift === "Bullish" ? "#22C55E" : explanation.oiShift === "Bearish" ? "#EF4444" : "#94A3B8"} />
      <Row label="Momentum" value={explanation.momentum} valueColor={explanation.momentum === "Strong" ? "#22C55E" : explanation.momentum === "Weak" ? "#EF4444" : "#3B82F6"} />
      <Row label="Volume" value={explanation.volume} />
      <Row label="PCR" value={explanation.pcr} />
      <Row label="Liquidity" value={explanation.liquidity} valueColor={explanation.liquidity === "High" ? "#22C55E" : explanation.liquidity === "Low" ? "#EF4444" : "#F59E0B"} />
      <Row label="Confidence" value={`${explanation.confidence.toFixed(1)}%`} valueColor={explanation.confidence >= 90 ? "#22C55E" : explanation.confidence >= 80 ? "#3B82F6" : "#F59E0B"} />

      {explanation.supportingFactors.length > 0 && (
        <div style={{ marginTop: 4 }}>
          <div style={{ color: "#64748B", fontSize: 9, fontWeight: 900, textTransform: "uppercase", marginBottom: 4 }}>
            Supporting Factors
          </div>
          <div style={{ display: "flex", flexWrap: "wrap", gap: 4 }}>
            {explanation.supportingFactors.map((factor) => (
              <span
                key={factor}
                style={{
                  background: "#22C55E1A",
                  border: "1px solid #22C55E33",
                  borderRadius: 4,
                  padding: "2px 6px",
                  color: "#22C55E",
                  fontSize: 9,
                  fontWeight: 700,
                }}
              >
                {factor}
              </span>
            ))}
          </div>
        </div>
      )}
    </div>
  );
});

function Row({ label, value, valueColor }: { label: string; value: string; valueColor?: string }) {
  return (
    <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", padding: "2px 0", borderBottom: "1px solid #1E293B" }}>
      <span style={{ color: "#64748B", fontSize: 10, fontWeight: 700 }}>{label}</span>
      <span style={{ color: valueColor ?? "#E2E8F0", fontSize: 11, fontWeight: 900, fontFamily: "'JetBrains Mono', monospace" }}>{value}</span>
    </div>
  );
}

export default _AIExplanation;
