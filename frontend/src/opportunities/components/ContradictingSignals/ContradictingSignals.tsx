import { memo } from "react";
import type { OpportunityDetail } from "../../types/opportunity";

interface Props {
  signals: OpportunityDetail["contradictingSignals"];
}

const _ContradictingSignals = memo(function ContradictingSignals({ signals }: Props) {
  const items = [
    { label: "High IV", active: signals.highIv },
    { label: "Weak Breadth", active: signals.weakBreadth },
    { label: "Resistance", active: signals.resistance },
    { label: "Low Liquidity", active: signals.lowLiquidity },
    { label: "Negative Divergence", active: signals.negativeDivergence },
  ];

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 6 }}>
      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 4 }}>
        {items.map((item) => (
          <div
            key={item.label}
            style={{
              display: "flex",
              alignItems: "center",
              gap: 6,
              padding: "4px 8px",
              background: item.active ? "#EF44441A" : "transparent",
              border: `1px solid ${item.active ? "#EF444433" : "#1E293B"}`,
              borderRadius: 6,
            }}
          >
            <div
              style={{
                width: 6,
                height: 6,
                borderRadius: "50%",
                background: item.active ? "#EF4444" : "#1E293B",
              }}
            />
            <span style={{ color: item.active ? "#EF4444" : "#64748B", fontSize: 10, fontWeight: 700 }}>
              {item.label}
            </span>
          </div>
        ))}
      </div>

      {signals.explanation && (
        <div
          style={{
            background: "#050A14",
            border: "1px solid #1E293B",
            borderRadius: 8,
            padding: "8px 10px",
            color: "#94A3B8",
            fontSize: 10,
            fontWeight: 600,
            lineHeight: 1.4,
          }}
        >
          {signals.explanation}
        </div>
      )}
    </div>
  );
});

export default _ContradictingSignals;
