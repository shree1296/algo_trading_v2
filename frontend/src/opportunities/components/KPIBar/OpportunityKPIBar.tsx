import { memo } from "react";
import { useOpportunitySummary } from "../../hooks/useOpportunitySummary";

function formatPct(v: number | null | undefined): string {
  if (v == null || !isFinite(v)) return "--";
  return `${v.toFixed(1)}%`;
}

function formatEV(v: number | null | undefined): string {
  if (v == null || !isFinite(v)) return "--";
  return v.toFixed(2);
}

const _OpportunityKPIBar = memo(function OpportunityKPIBar() {
  const { summary, loading } = useOpportunitySummary();

  const items = [
    { label: "Total Opportunities", value: loading ? "--" : String(summary?.totalOpportunities ?? "--"), color: "#F8FAFC" },
    { label: "Tradable", value: loading ? "--" : String(summary?.tradable ?? "--"), color: "#22C55E" },
    { label: "Watchlist", value: loading ? "--" : String(summary?.watchlist ?? "--"), color: "#F59E0B" },
    { label: "Avg Confidence", value: loading ? "--" : formatPct(summary?.averageConfidence), color: "#3B82F6" },
    { label: "Avg EV", value: loading ? "--" : formatEV(summary?.averageEV), color: "#A855F7" },
    { label: "Market Bias", value: loading ? "--" : summary?.marketBias ?? "---", color: "#22C55E" },
    { label: "Active Strategies", value: loading ? "--" : (summary?.activeStrategies?.length ?? 0) > 0 ? String(summary!.activeStrategies.length) : "0", color: "#F8FAFC" },
  ];

  return (
    <div style={{ display: "grid", gridTemplateColumns: "repeat(7, 1fr)", gap: 8, padding: "12px 0" }}>
      {items.map((item) => (
        <div
          key={item.label}
          style={{
            background: "#11151C",
            border: "1px solid #262F3D",
            borderRadius: 10,
            padding: "10px 12px",
            display: "flex",
            flexDirection: "column",
            gap: 4,
          }}
        >
          <div style={{ color: "#64748B", fontSize: 9, fontWeight: 900, textTransform: "uppercase", letterSpacing: "0.08em" }}>
            {item.label}
          </div>
          <div style={{ color: item.color, fontSize: 18, fontWeight: 900, lineHeight: 1.1, fontFamily: "'JetBrains Mono', monospace" }}>
            {item.value}
          </div>
        </div>
      ))}
    </div>
  );
});

export default _OpportunityKPIBar;
