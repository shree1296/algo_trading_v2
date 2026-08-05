import { memo, useMemo } from "react";
import { useClosedTrades } from "../../hooks/useClosedTrades";

function Panel({ children }: { children: React.ReactNode }) {
  return (
    <div style={{ background: "#11151C", border: "1px solid #262F3D", borderRadius: 10, padding: "10px 14px", display: "flex", flexDirection: "column" }}>
      <div style={{ color: "#F8FAFC", fontSize: 10, fontWeight: 900, textTransform: "uppercase", letterSpacing: "0.08em", marginBottom: 8 }}>
        Closed Trades
      </div>
      {children}
    </div>
  );
}

const _ClosedTradesPanel = memo(function ClosedTradesPanel() {
  const { data, loading } = useClosedTrades();

  const trades = useMemo(() => data.trades ?? [], [data.trades]);

  const headerStyle: React.CSSProperties = {
    position: "sticky", top: 0, zIndex: 2, background: "#0B1220",
    borderBottom: "1px solid #262F3D", padding: "6px 4px",
    color: "#64748B", fontSize: 8, fontWeight: 900,
    textTransform: "uppercase", letterSpacing: "0.06em", whiteSpace: "nowrap",
  };

  if (loading && trades.length === 0) {
    return <Panel><div style={{ color: "#64748B", fontSize: 11, textAlign: "center", padding: 20 }}>Loading closed trades...</div></Panel>;
  }

  return (
    <Panel>
      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr 1fr 60px 60px 60px 80px 60px", gap: 4, ...headerStyle }}>
        <div>Exit Time</div><div>Symbol</div><div>Strategy</div><div>Qty</div><div>P/L</div><div>Result</div><div>Holding</div><div>Reason</div>
      </div>
      <div style={{ maxHeight: 240, overflowY: "auto" }}>
        {trades.slice(-50).map((t, i) => (
          <div key={t.executionId || i} style={{ display: "grid", gridTemplateColumns: "1fr 1fr 1fr 60px 60px 60px 80px 60px", gap: 4, padding: "3px 0", borderBottom: "1px solid #1E293B", fontSize: 9, fontWeight: 700, fontFamily: "'JetBrains Mono', monospace", color: "#E2E8F0" }}>
            <div style={{ color: "#64748B", fontSize: 8 }}>{new Date(t.exitTime).toLocaleTimeString()}</div>
            <div style={{ color: "#F8FAFC" }}>{t.symbol}</div>
            <div style={{ color: "#94A3B8" }}>{t.strategy}</div>
            <div>{t.quantity}</div>
            <div style={{ color: t.profitLoss >= 0 ? "#22C55E" : "#EF4444" }}>₹{t.profitLoss.toLocaleString()}</div>
            <div style={{ color: t.result === "WON" ? "#22C55E" : t.result === "LOST" ? "#EF4444" : "#F59E0B" }}>{t.result}</div>
            <div style={{ color: "#94A3B8" }}>{t.holdingTime > 0 ? `${t.holdingTime}h` : "--"}</div>
            <div style={{ color: "#94A3B8", overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>{t.reason || "--"}</div>
          </div>
        ))}
      </div>
      {trades.length === 0 && !loading && (
        <div style={{ color: "#64748B", fontSize: 11, textAlign: "center", padding: 20 }}>No closed trades yet</div>
      )}
    </Panel>
  );
});

export default _ClosedTradesPanel;
