import { memo, useMemo } from "react";
import { useOpenPositions } from "../../hooks/useOpenPositions";

const _OpenPositionsPanel = memo(function OpenPositionsPanel() {
  const { data, loading } = useOpenPositions();

  const positions = useMemo(() => data.positions ?? [], [data.positions]);

  const headerStyle: React.CSSProperties = {
    color: "#64748B", fontSize: 8, fontWeight: 900, textTransform: "uppercase",
    letterSpacing: "0.06em", padding: "6px 4px", borderBottom: "1px solid #262F3D",
    whiteSpace: "nowrap",
  };

  const cellStyle = (color = "#E2E8F0"): React.CSSProperties => ({
    padding: "4px 4px", fontSize: 10, fontWeight: 700,
    fontFamily: "'JetBrains Mono', monospace", color, textAlign: "right" as const,
    borderBottom: "1px solid #1E293B",
  });

  if (loading && positions.length === 0) {
    return <Panel><div style={{ color: "#64748B", fontSize: 11, textAlign: "center", padding: 20 }}>Loading positions...</div></Panel>;
  }

  if (positions.length === 0) {
    return <Panel><div style={{ color: "#64748B", fontSize: 11, textAlign: "center", padding: 20 }}>No open positions</div></Panel>;
  }

  return (
    <Panel>
      <div style={{ color: "#F8FAFC", fontSize: 10, fontWeight: 900, textTransform: "uppercase", letterSpacing: "0.08em", marginBottom: 6 }}>Open Positions ({positions.length})</div>
      <div style={{ display: "grid", gridTemplateColumns: "80px 60px 50px 70px 70px 70px 80px 70px", gap: 2, ...headerStyle }}>
        <div>Symbol</div><div>Direction</div><div>Qty</div><div>Entry</div><div>Current</div><div>Unrealized</div><div>Today P/L</div><div>Status</div>
      </div>
      <div style={{ maxHeight: 280, overflowY: "auto" }}>
        {positions.map((p, i) => (
          <div key={`${p.symbol}-${i}`} style={{ display: "grid", gridTemplateColumns: "80px 60px 50px 70px 70px 70px 80px 70px", gap: 2 }}>
            <div style={cellStyle("#F59E0B")}>{p.symbol}</div>
            <div style={cellStyle(p.direction === "LONG" ? "#22C55E" : "#EF4444")}>{p.direction}</div>
            <div style={cellStyle()}>{p.quantity}</div>
            <div style={cellStyle()}>{p.averageEntry.toFixed(2)}</div>
            <div style={cellStyle()}>{p.currentPrice.toFixed(2)}</div>
            <div style={cellStyle(p.unrealizedPnl >= 0 ? "#22C55E" : "#EF4444")}>{p.unrealizedPnl >= 0 ? "+" : ""}{p.unrealizedPnl.toFixed(0)}</div>
            <div style={cellStyle(p.todayPnl >= 0 ? "#22C55E" : "#EF4444")}>{p.todayPnl >= 0 ? "+" : ""}{p.todayPnl.toFixed(0)}</div>
            <div style={cellStyle("#94A3B8")}>{p.status}</div>
          </div>
        ))}
      </div>
    </Panel>
  );
});

function Panel({ children }: { children: React.ReactNode }) {
  return (
    <div style={{ background: "#11151C", border: "1px solid #262F3D", borderRadius: 10, padding: "10px 12px", height: "100%", display: "flex", flexDirection: "column" }}>
      {children}
    </div>
  );
}

export default _OpenPositionsPanel;

