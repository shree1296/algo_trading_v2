import React, { memo } from "react";
import { useMarketBreadth } from "../../hooks/useMarketBreadth";

/** Market Breadth — participation metrics with progress bars */

const Bar: React.FC<{ label: string; value: number; max: number; color?: string }> = memo(({ label, value, max, color = "#22C55E" }) => {
  const pct = max > 0 ? Math.min((value / max) * 100, 100) : 0;
  return (
    <div style={{ marginBottom: 6 }}>
      <div style={{ display: "flex", justifyContent: "space-between", fontSize: 10, fontWeight: 700, color: "#94A3B8", marginBottom: 2 }}>
        <span>{label}</span>
        <span style={{ color: "#F8FAFC" }}>{value.toLocaleString()}</span>
      </div>
      <div style={{ height: 6, borderRadius: 3, background: "#1E293B", overflow: "hidden" }}>
        <div style={{ height: "100%", width: `${pct}%`, borderRadius: 3, background: color, transition: "width 0.3s" }} />
      </div>
    </div>
  );
});
Bar.displayName = "BreadthBar";

const Stat: React.FC<{ label: string; value: string; color?: string }> = memo(({ label, value, color = "#F8FAFC" }) => (
  <div style={{ textAlign: "center", padding: "4px 6px", border: "1px solid #1E293B", borderRadius: 6, background: "#050A14" }}>
    <div style={{ fontSize: 9, fontWeight: 700, color: "#64748B", textTransform: "uppercase" }}>{label}</div>
    <div style={{ fontSize: 14, fontWeight: 900, color }}>{value}</div>
  </div>
));
Stat.displayName = "BreadthStat";

const MarketBreadth: React.FC = memo(() => {
  const { breadth, loading, error } = useMarketBreadth();

  if (error) {
    return (
      <div style={{ height: "100%", display: "flex", alignItems: "center", justifyContent: "center", color: "#EF4444", fontSize: 11, fontWeight: 700 }}>
        Breadth unavailable
      </div>
    );
  }

  if (!breadth && loading) {
    return (
      <div style={{ height: "100%", display: "flex", alignItems: "center", justifyContent: "center", color: "#64748B", fontSize: 10, fontWeight: 700 }}>
        Loading breadth...
      </div>
    );
  }

  if (!breadth) {
    return (
      <div style={{ height: "100%", display: "flex", alignItems: "center", justifyContent: "center", color: "#64748B", fontSize: 10, fontWeight: 700 }}>
        No breadth data
      </div>
    );
  }

  const total = breadth.advancers + breadth.decliners || 1;

  return (
    <section style={{ height: "100%", background: "#11151C", border: "1px solid #262F3D", borderRadius: 16, padding: 14, display: "flex", flexDirection: "column", overflow: "hidden" }}>
      <header style={{ fontSize: 10, fontWeight: 900, color: "#F8FAFC", textTransform: "uppercase", letterSpacing: "0.08em", marginBottom: 8, flexShrink: 0 }}>
        Market Breadth
      </header>

      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr 1fr", gap: 4, marginBottom: 10, flexShrink: 0 }}>
        <Stat label="Advancers" value={breadth.advancers.toLocaleString()} color="#22C55E" />
        <Stat label="Decliners" value={breadth.decliners.toLocaleString()} color="#EF4444" />
        <Stat label="A/D Ratio" value={breadth.advanceDeclineRatio.toFixed(2)} color={breadth.advanceDeclineRatio >= 1 ? "#22C55E" : "#EF4444"} />
        <Stat label="New Highs" value={breadth.newHighs52w.toLocaleString()} color="#22C55E" />
        <Stat label="New Lows" value={breadth.newLows52w.toLocaleString()} color="#EF4444" />
        <Stat label="Breadth Score" value={`${breadth.breadthScore.toFixed(0)}%`} color={breadth.breadthScore >= 50 ? "#22C55E" : "#EF4444"} />
      </div>

      <div style={{ flex: 1, minHeight: 0, overflow: "hidden" }}>
        <Bar label="Above 20 EMA" value={breadth.above20Ema} max={total} />
        <Bar label="Above 50 EMA" value={breadth.above50Ema} max={total} />
        <Bar label="Above 200 EMA" value={breadth.above200Ema} max={total} color="#3B82F6" />
        <Bar label="Gap Up" value={breadth.gapUp} max={total} color="#22C55E" />
        <Bar label="Gap Down" value={breadth.gapDown} max={total} color="#EF4444" />
        <div style={{ fontSize: 10, color: "#94A3B8", marginTop: 4 }}>
          Avg Volume: {breadth.averageVolume.toLocaleString()}
        </div>
      </div>
    </section>
  );
});
MarketBreadth.displayName = "MarketBreadth";

export default MarketBreadth;
