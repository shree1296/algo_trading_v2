import React, { memo } from "react";
import { useMarketSummary } from "../../hooks/useMarketSummary";

/** KPI Strip — quick market pulse */

const Metric: React.FC<{ label: string; value: string; color?: string }> = memo(({ label, value, color = "#F8FAFC" }) => (
  <div style={{ minWidth: 0, border: "1px solid #1E293B", borderRadius: 8, background: "#050A14", padding: "6px 10px" }}>
    <div style={{ color: "#64748B", fontSize: 9, fontWeight: 900, textTransform: "uppercase", letterSpacing: "0.06em", marginBottom: 2 }}>{label}</div>
    <div style={{ color, fontSize: 13, fontWeight: 900, lineHeight: 1.2 }}>{value}</div>
  </div>
));
Metric.displayName = "MarketKPIMetric";

const MarketKPIBar: React.FC = memo(() => {
  const { summary, loading, error } = useMarketSummary();

  if (error) {
    return (
      <div style={{ display: "flex", gap: 8, padding: "6px 0", color: "#EF4444", fontSize: 10, fontWeight: 700 }}>
        Market data unavailable
      </div>
    );
  }

  const items = [
    { label: "NIFTY", value: summary?.nifty != null ? summary.nifty.toLocaleString() : loading ? "..." : "--" },
    { label: "BANKNIFTY", value: summary?.banknifty != null ? summary.banknifty.toLocaleString() : loading ? "..." : "--" },
    { label: "VIX", value: summary?.vix != null ? summary.vix.toFixed(2) : loading ? "..." : "--" },
    {
      label: "ADV/DEC",
      value: summary?.advanceDecline != null ? `${summary.advanceDecline.advancers}/${summary.advanceDecline.decliners}` : loading ? "..." : "--",
      color: summary?.advanceDecline && summary.advanceDecline.ratio >= 1 ? "#22C55E" : "#EF4444",
    },
    { label: "REGIME", value: summary?.marketRegime ?? (loading ? "..." : "--"), color: "#F59E0B" },
    {
      label: "MONEY FLOW",
      value: summary?.moneyFlow != null ? (summary.moneyFlow >= 0 ? `+${summary.moneyFlow}` : `${summary.moneyFlow}`) : loading ? "..." : "--",
      color: summary?.moneyFlow != null && summary.moneyFlow >= 0 ? "#22C55E" : "#EF4444",
    },
    {
      label: "STRENGTH",
      value: summary?.overallStrength != null ? `${summary.overallStrength.toFixed(0)}%` : loading ? "..." : "--",
      color: summary?.overallStrength != null && summary.overallStrength >= 50 ? "#22C55E" : "#EF4444",
    },
    { label: "SENTIMENT", value: summary?.marketSentiment ?? (loading ? "..." : "--"), color: "#3B82F6" },
  ];

  return (
    <div style={{ display: "flex", gap: 8, padding: "6px 0" }}>
      {items.map((item) => (
        <Metric key={item.label} label={item.label} value={item.value} color={item.color} />
      ))}
    </div>
  );
});
MarketKPIBar.displayName = "MarketKPIBar";

export default MarketKPIBar;
