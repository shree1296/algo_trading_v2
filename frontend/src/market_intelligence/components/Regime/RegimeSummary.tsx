import React, { memo } from "react";
import { useMarketRegime } from "../../hooks/useMarketRegime";

const regimeColors: Record<string, string> = {
  Trending: "#22C55E",
  Range: "#F59E0B",
  Volatile: "#EF4444",
  "Low Volatility": "#3B82F6",
  Breakout: "#22C55E",
  Distribution: "#EF4444",
  Accumulation: "#22C55E",
  Expansion: "#22C55E",
  Compression: "#F59E0B",
};

const RegimeSummary: React.FC = memo(() => {
  const { regime, loading, error } = useMarketRegime();

  if (error) {
    return (
      <div style={{ height: "100%", display: "flex", alignItems: "center", justifyContent: "center", color: "#EF4444", fontSize: 11, fontWeight: 700 }}>
        Regime unavailable
      </div>
    );
  }

  if (!regime && loading) {
    return (
      <div style={{ height: "100%", display: "flex", alignItems: "center", justifyContent: "center", color: "#64748B", fontSize: 10, fontWeight: 700 }}>
        Loading regime...
      </div>
    );
  }

  if (!regime) {
    return (
      <div style={{ height: "100%", display: "flex", alignItems: "center", justifyContent: "center", color: "#64748B", fontSize: 10, fontWeight: 700 }}>
        No regime data
      </div>
    );
  }

  const color = regimeColors[regime.regime] ?? "#94A3B8";

  return (
    <section style={{ height: "100%", background: "#11151C", border: "1px solid #262F3D", borderRadius: 16, padding: 14, display: "flex", flexDirection: "column", overflow: "hidden" }}>
      <header style={{ fontSize: 10, fontWeight: 900, color: "#F8FAFC", textTransform: "uppercase", letterSpacing: "0.08em", marginBottom: 8, flexShrink: 0 }}>
        Regime Summary
      </header>

      <div style={{ flex: 1, display: "flex", flexDirection: "column", gap: 6 }}>
        <div style={{ fontSize: 24, fontWeight: 900, color, lineHeight: 1.1 }}>{regime.regime}</div>

        <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 4 }}>
          <div style={{ border: "1px solid #1E293B", borderRadius: 8, background: "#050A14", padding: "6px 8px" }}>
            <div style={{ fontSize: 9, fontWeight: 700, color: "#64748B", textTransform: "uppercase" }}>Confidence</div>
            <div style={{ fontSize: 16, fontWeight: 900, color: "#F8FAFC" }}>{regime.confidence.toFixed(0)}%</div>
          </div>
          <div style={{ border: "1px solid #1E293B", borderRadius: 8, background: "#050A14", padding: "6px 8px" }}>
            <div style={{ fontSize: 9, fontWeight: 700, color: "#64748B", textTransform: "uppercase" }}>Duration</div>
            <div style={{ fontSize: 16, fontWeight: 900, color: "#F8FAFC" }}>{regime.duration}</div>
          </div>
        </div>

        <div style={{ flex: 1, minHeight: 0, border: "1px solid #1E293B", borderRadius: 8, background: "#050A14", padding: "6px 8px", overflow: "auto" }}>
          <div style={{ fontSize: 9, fontWeight: 700, color: "#64748B", textTransform: "uppercase", marginBottom: 4 }}>Supporting Evidence</div>
          {regime.supportingEvidence.length > 0 ? (
            regime.supportingEvidence.map((evidence, i) => (
              <div key={i} style={{ fontSize: 10, color: "#CBD5E1", marginBottom: 2, lineHeight: 1.3 }}>
                • {evidence}
              </div>
            ))
          ) : (
            <div style={{ fontSize: 10, color: "#64748B" }}>No evidence available</div>
          )}
        </div>
      </div>
    </section>
  );
});
RegimeSummary.displayName = "RegimeSummary";

export default RegimeSummary;
