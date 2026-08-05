import React, { memo } from "react";
import { useMarketCommentary } from "../../hooks/useMarketCommentary";

const MarketCommentary: React.FC = memo(() => {
  const { commentary, loading, error } = useMarketCommentary();

  if (error) {
    return (
      <section style={{ background: "#11151C", border: "1px solid #262F3D", borderRadius: 16, padding: 14 }}>
        <div style={{ color: "#EF4444", fontSize: 11, fontWeight: 700 }}>Commentary unavailable</div>
      </section>
    );
  }

  return (
    <section style={{ background: "#11151C", border: "1px solid #262F3D", borderRadius: 16, padding: 14, display: "flex", flexDirection: "column" }}>
      <header style={{ fontSize: 10, fontWeight: 900, color: "#F8FAFC", textTransform: "uppercase", letterSpacing: "0.08em", marginBottom: 8, flexShrink: 0 }}>
        Market Commentary
      </header>

      {(!commentary && loading) ? (
        <div style={{ color: "#64748B", fontSize: 10, fontWeight: 700, textAlign: "center", padding: 20 }}>
          Loading commentary...
        </div>
      ) : !commentary ? (
        <div style={{ color: "#64748B", fontSize: 10, fontWeight: 700, textAlign: "center", padding: 20 }}>
          No commentary data
        </div>
      ) : (
        <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
          {/* Regime */}
          <div style={{ border: "1px solid #1E293B", borderRadius: 8, background: "#050A14", padding: "8px 10px" }}>
            <div style={{ fontSize: 9, fontWeight: 700, color: "#22C55E", textTransform: "uppercase", marginBottom: 2 }}>Market Regime: {commentary.regime}</div>
            <div style={{ fontSize: 11, fontWeight: 500, color: "#CBD5E1", lineHeight: 1.4 }}>{commentary.summary}</div>
          </div>

          {/* Sector highlights */}
          {commentary.sectorHighlights.length > 0 && (
            <div style={{ border: "1px solid #1E293B", borderRadius: 8, background: "#050A14", padding: "8px 10px" }}>
              <div style={{ fontSize: 9, fontWeight: 700, color: "#F59E0B", textTransform: "uppercase", marginBottom: 4 }}>Sector Highlights</div>
              {commentary.sectorHighlights.map((sh, i) => (
                <div key={i} style={{ fontSize: 10, color: "#CBD5E1", marginBottom: 2, lineHeight: 1.3 }}>• {sh.sector}: {sh.note}</div>
              ))}
            </div>
          )}

          {/* Money flow & breadth notes */}
          <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 6 }}>
            <div style={{ border: "1px solid #1E293B", borderRadius: 8, background: "#050A14", padding: "8px 10px" }}>
              <div style={{ fontSize: 9, fontWeight: 700, color: "#3B82F6", textTransform: "uppercase", marginBottom: 2 }}>Money Flow</div>
              <div style={{ fontSize: 10, color: "#CBD5E1", lineHeight: 1.3 }}>{commentary.moneyFlowNote}</div>
            </div>
            <div style={{ border: "1px solid #1E293B", borderRadius: 8, background: "#050A14", padding: "8px 10px" }}>
              <div style={{ fontSize: 9, fontWeight: 700, color: "#22C55E", textTransform: "uppercase", marginBottom: 2 }}>Breadth</div>
              <div style={{ fontSize: 10, color: "#CBD5E1", lineHeight: 1.3 }}>{commentary.breadthNote}</div>
            </div>
          </div>

          {/* Outlook */}
          <div style={{ border: "1px solid #1E293B", borderRadius: 8, background: "#050A14", padding: "8px 10px" }}>
            <div style={{ fontSize: 9, fontWeight: 700, color: "#A855F7", textTransform: "uppercase", marginBottom: 2 }}>Outlook</div>
            <div style={{ fontSize: 11, fontWeight: 600, color: "#E2E8F0", lineHeight: 1.4 }}>{commentary.outlook}</div>
          </div>
        </div>
      )}
    </section>
  );
});
MarketCommentary.displayName = "MarketCommentary";

export default MarketCommentary;
