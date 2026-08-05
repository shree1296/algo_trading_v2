import { memo, useState } from "react";
import { useEquityCurve } from "../../hooks/useEquityCurve";

const TIMEFRAMES = ["1D", "1W", "1M", "3M", "6M", "1Y", "All"];

function Panel({ children }: { children: React.ReactNode }) {
  return (
    <div style={{ background: "#11151C", border: "1px solid #262F3D", borderRadius: 10, padding: "10px 14px" }}>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 8 }}>
        <div style={{ color: "#F8FAFC", fontSize: 10, fontWeight: 900, textTransform: "uppercase", letterSpacing: "0.08em" }}>
          Equity Curve
        </div>
      </div>
      {children}
    </div>
  );
}

const _EquityCurvePanel = memo(function EquityCurvePanel() {
  const [timeframe, setTimeframe] = useState("1M");
  // Backend owns timeframe filtering (PerformanceEngine). The frontend only
  // requests the selected range and renders the returned points as-is.
  const { data, loading } = useEquityCurve(timeframe);

  const points = data.points ?? [];

  // Timeframe-adjusted series is backend-owned. No client-side filtering.
  const filtered = points;

  // Simple ASCII equity chart when no canvas available
  const maxEquity = filtered.length > 0 ? Math.max(...filtered.map((p) => p.equity)) : 0;
  const minEquity = filtered.length > 0 ? Math.min(...filtered.map((p) => p.equity)) : 0;
  const range = maxEquity - minEquity || 1;

  if (loading && points.length === 0) {
    return (
      <Panel>
        <div style={{ color: "#64748B", fontSize: 11, textAlign: "center", padding: 30 }}>Loading equity curve...</div>
      </Panel>
    );
  }

  return (
    <Panel>
      {/* Timeframe selector */}
      <div style={{ display: "flex", gap: 4, marginBottom: 8 }}>
        {TIMEFRAMES.map((tf) => (
          <button
            key={tf}
            onClick={() => setTimeframe(tf)}
            style={{
              background: timeframe === tf ? "#1E293B" : "transparent",
              border: timeframe === tf ? "1px solid #3B82F6" : "1px solid #262F3D",
              color: timeframe === tf ? "#60A5FA" : "#64748B",
              borderRadius: 4, padding: "2px 6px", fontSize: 8, fontWeight: 700, cursor: "pointer",
            }}
          >
            {tf}
          </button>
        ))}
      </div>

      {/* Mini bar chart representation */}
      <div style={{ display: "flex", alignItems: "flex-end", gap: 2, height: 120, padding: "4px 0" }}>
        {filtered.slice(-60).map((p, i) => {
          const h = ((p.equity - minEquity) / range) * 100;
          return (
            <div
              key={i}
              title={`${p.time}: ₹${p.equity.toLocaleString()}`}
              style={{
                flex: 1, background: p.drawdown > 0 ? "#EF444480" : "#22C55E80",
                height: `${Math.max(h, 2)}%`, borderRadius: "2px 2px 0 0",
                minWidth: 2, transition: "height 0.3s",
              }}
            />
          );
        })}
      </div>

      {/* Summary stats */}
      {filtered.length > 0 && (
        <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr 1fr", gap: 4, marginTop: 8 }}>
          <div style={{ background: "#050A14", border: "1px solid #1E293B", borderRadius: 6, padding: "4px 6px" }}>
            <div style={{ color: "#64748B", fontSize: 7, fontWeight: 900, textTransform: "uppercase" }}>Equity</div>
            <div style={{ color: "#F8FAFC", fontSize: 10, fontWeight: 900 }}>₹{filtered[filtered.length - 1]?.equity.toLocaleString() ?? "--"}</div>
          </div>
          <div style={{ background: "#050A14", border: "1px solid #1E293B", borderRadius: 6, padding: "4px 6px" }}>
            <div style={{ color: "#64748B", fontSize: 7, fontWeight: 900, textTransform: "uppercase" }}>Balance</div>
            <div style={{ color: "#F8FAFC", fontSize: 10, fontWeight: 900 }}>₹{filtered[filtered.length - 1]?.balance.toLocaleString() ?? "--"}</div>
          </div>
          <div style={{ background: "#050A14", border: "1px solid #1E293B", borderRadius: 6, padding: "4px 6px" }}>
            <div style={{ color: "#64748B", fontSize: 7, fontWeight: 900, textTransform: "uppercase" }}>Drawdown</div>
            <div style={{ color: "#EF4444", fontSize: 10, fontWeight: 900 }}>{filtered[filtered.length - 1]?.drawdown.toFixed(1) ?? "--"}%</div>
          </div>
        </div>
      )}
    </Panel>
  );
});

export default _EquityCurvePanel;
