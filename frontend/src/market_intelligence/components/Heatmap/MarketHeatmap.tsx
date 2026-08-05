import React, { memo, useState, useMemo } from "react";
import { useMarketHeatmap } from "../../hooks/useMarketHeatmap";

const MarketHeatmap: React.FC = memo(() => {
  const { items, loading, error } = useMarketHeatmap();
  const [sectorFilter, setSectorFilter] = useState("All");

  const sectors = useMemo(() => {
    const set = new Set(items.map((i) => i.sector));
    return ["All", ...Array.from(set).sort()];
  }, [items]);

  const filtered = sectorFilter === "All" ? items : items.filter((i) => i.sector === sectorFilter);
  const top100 = filtered.slice(0, 100);

  if (error) {
    return (
      <section style={{ background: "#11151C", border: "1px solid #262F3D", borderRadius: 16, padding: 14 }}>
        <div style={{ color: "#EF4444", fontSize: 11, fontWeight: 700 }}>Heatmap unavailable</div>
      </section>
    );
  }

  return (
    <section style={{ background: "#11151C", border: "1px solid #262F3D", borderRadius: 16, padding: 14, display: "flex", flexDirection: "column" }}>
      <header style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 8, flexShrink: 0 }}>
        <span style={{ fontSize: 10, fontWeight: 900, color: "#F8FAFC", textTransform: "uppercase", letterSpacing: "0.08em" }}>
          Market Heatmap
        </span>
        <select
          value={sectorFilter}
          onChange={(e) => setSectorFilter(e.target.value)}
          style={{
            background: "#050A14", border: "1px solid #1E293B", borderRadius: 6, color: "#F8FAFC",
            fontSize: 10, padding: "4px 8px", outline: "none",
          }}
        >
          {sectors.map((s) => <option key={s} value={s}>{s}</option>)}
        </select>
      </header>

      <div style={{ display: "flex", flexWrap: "wrap", gap: 3, justifyContent: "center" }}>
        {loading ? (
          <div style={{ color: "#64748B", fontSize: 10, fontWeight: 700, textAlign: "center", padding: 20, width: "100%" }}>Loading heatmap...</div>
        ) : top100.length === 0 ? (
          <div style={{ color: "#64748B", fontSize: 10, fontWeight: 700, textAlign: "center", padding: 20, width: "100%" }}>No heatmap data</div>
        ) : (
          top100.map((item) => {
            // Backend-supplied rendering value — HeatmapEngine owns color.
            // The frontend NEVER computes heatmap colors.
            const bg = item.color;

            return (
              <div
                key={item.symbol}
                title={`${item.symbol} (${item.sector}): ${item.dailyChange >= 0 ? "+" : ""}${item.dailyChange.toFixed(2)}% | Vol: ${item.volume.toLocaleString()}`}
                style={{
                  width: 48, height: 48, borderRadius: 6, display: "flex", flexDirection: "column",
                  alignItems: "center", justifyContent: "center", background: bg, color: "#F8FAFC",
                  fontSize: 8, fontWeight: 700, cursor: "pointer", border: "1px solid rgba(255,255,255,0.1)",
                }}
              >
                <span style={{ fontSize: 8, lineHeight: 1.1 }}>{item.symbol}</span>
                <span style={{ fontSize: 7, lineHeight: 1.1 }}>{item.dailyChange >= 0 ? "+" : ""}{item.dailyChange.toFixed(1)}%</span>
              </div>
            );
          })
        )}
      </div>
    </section>
  );
});
MarketHeatmap.displayName = "MarketHeatmap";

export default MarketHeatmap;
