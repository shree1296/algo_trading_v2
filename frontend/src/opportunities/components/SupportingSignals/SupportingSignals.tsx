import { memo } from "react";
import type { OpportunityDetail } from "../../types/opportunity";

interface Props {
  signals: OpportunityDetail["supportingSignals"];
}

const _SupportingSignals = memo(function SupportingSignals({ signals }: Props) {
  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 6 }}>
      <Row label="Scanner Agreement" value={`${signals.scannerAgreement.toFixed(1)}%`} valueColor={signals.scannerAgreement >= 90 ? "#22C55E" : signals.scannerAgreement >= 80 ? "#3B82F6" : "#F59E0B"} />
      <Row label="Brain Score" value={`${signals.brainScore.toFixed(1)}%`} valueColor={signals.brainScore >= 90 ? "#22C55E" : signals.brainScore >= 80 ? "#3B82F6" : "#F59E0B"} />
      <Row label="Probability" value={`${signals.probability.toFixed(1)}%`} valueColor={signals.probability >= 90 ? "#22C55E" : signals.probability >= 80 ? "#3B82F6" : "#F59E0B"} />
      <Row label="Feature Count" value={String(signals.featureCount)} />
      <Row label="Pattern Match" value={signals.patternMatch} />

      {signals.confidenceDrivers.length > 0 && (
        <div style={{ marginTop: 4 }}>
          <div style={{ color: "#64748B", fontSize: 9, fontWeight: 900, textTransform: "uppercase", marginBottom: 4 }}>
            Confidence Drivers
          </div>
          {signals.confidenceDrivers.map((cd) => (
            <Row key={cd.driver} label={cd.driver} value={cd.value} />
          ))}
        </div>
      )}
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

export default _SupportingSignals;
