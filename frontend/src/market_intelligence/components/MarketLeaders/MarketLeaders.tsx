import React, { memo, useState } from "react";
import { useMarketLeaders } from "../../hooks/useMarketLeaders";

type Tab = "highs" | "lows" | "breakouts";

const MarketLeaders: React.FC = memo(() => {
  const { leaders, loading, error } = useMarketLeaders();
  const [tab, setTab] = useState<Tab>("highs");

  if (error) {
    return (
      <section style={{ height: "100%", background: "#11151C", border: "1px solid #262F3D", borderRadius: 16, padding: 14, display: "flex", flexDirection: "column" }}>
        <div style={{ color: "#EF4444", fontSize: 11, fontWeight: 700 }}>Leaders unavailable</div>
      </section>
    );
  }

  const tabs: { key: Tab; label: string }[] = [
    { key: "highs", label: "New Highs" },
    { key: "lows", label: "New Lows" },
    { key: "breakouts", label: "Breakouts" },
  ];

  const renderTable = (rows: { symbol: string; price: number; volume?: number }[] | undefined, emptyMsg: string) => {
    if (!rows || rows.length === 0) return <div style={{ color: "#64748B", fontSize: 10, fontWeight: 700, textAlign: "center", padding: 20 }}>{emptyMsg}</div>;
    return (
      <div style={{ display: "flex", flexDirection: "column", gap: 2 }}>
        <div style={{ display: "grid", gridTemplateColumns: "1fr 48px 48px", gap: 4, padding: "4px 6px", borderBottom: "1px solid #1E293B", fontSize: 8, fontWeight: 700, color: "#64748B", textTransform: "uppercase" }}>
          <div>Symbol</div>
          <div style={{ textAlign: "right" }}>Price</div>
          <div style={{ textAlign: "right" }}>Vol</div>
        </div>
        {rows.slice(0, 15).map((r) => (
          <div key={r.symbol} style={{ display: "grid", gridTemplateColumns: "1fr 48px 48px", gap: 4, padding: "3px 6px", fontSize: 10, fontWeight: 700, color: "#E2E8F0" }}>
            <div>{r.symbol}</div>
            <div style={{ textAlign: "right" }}>{r.price.toFixed(1)}</div>
            <div style={{ textAlign: "right", color: "#64748B" }}>{r.volume ? (r.volume / 1e5).toFixed(1) + "L" : "--"}</div>
          </div>
        ))}
      </div>
    );
  };

  return (
    <section style={{ height: "100%", background: "#11151C", border: "1px solid #262F3D", borderRadius: 16, padding: 14, display: "flex", flexDirection: "column", overflow: "hidden" }}>
      <header style={{ fontSize: 10, fontWeight: 900, color: "#F8FAFC", textTransform: "uppercase", letterSpacing: "0.08em", marginBottom: 8, flexShrink: 0 }}>
        New Highs / New Lows
      </header>

      {/* Tabs */}
      <div style={{ display: "flex", gap: 4, marginBottom: 8, flexShrink: 0 }}>
        {tabs.map((t) => (
          <button
            key={t.key}
            onClick={() => setTab(t.key)}
            style={{
              background: tab === t.key ? "#1E293B" : "transparent",
              border: "1px solid #1E293B", borderRadius: 6, padding: "4px 10px",
              color: tab === t.key ? "#F8FAFC" : "#64748B", fontSize: 9,
              fontWeight: 700, textTransform: "uppercase", cursor: "pointer",
            }}
          >
            {t.label}
          </button>
        ))}
      </div>

      <div style={{ flex: 1, minHeight: 0, border: "1px solid #1E293B", borderRadius: 8, background: "#050A14", overflow: "auto" }}>
        {loading ? (
          <div style={{ color: "#64748B", fontSize: 10, fontWeight: 700, textAlign: "center", padding: 20 }}>Loading...</div>
        ) : tab === "highs" ? (
          renderTable(leaders?.highs52w, "No 52-week highs")
        ) : tab === "lows" ? (
          renderTable(leaders?.lows52w, "No 52-week lows")
        ) : (
          <div>
            <div style={{ borderBottom: "1px solid #1E293B", padding: "6px 8px" }}>
              <div style={{ fontSize: 9, fontWeight: 700, color: "#22C55E", marginBottom: 4 }}>Strong Breakouts</div>
              {renderTable(leaders?.strongBreakouts, "No breakouts")}
            </div>
            <div style={{ padding: "6px 8px" }}>
              <div style={{ fontSize: 9, fontWeight: 700, color: "#EF4444", marginBottom: 4 }}>Weak Breakdowns</div>
              {renderTable(leaders?.weakBreakdowns, "No breakdowns")}
            </div>
          </div>
        )}
      </div>
    </section>
  );
});
MarketLeaders.displayName = "MarketLeaders";

export default MarketLeaders;
