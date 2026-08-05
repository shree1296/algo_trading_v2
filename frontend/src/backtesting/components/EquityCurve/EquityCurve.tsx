import { memo } from "react";
import { useEquityCurve } from "../../hooks/useEquityCurve";

function fmtMoney(v: number): string {
  return v.toLocaleString("en-IN", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
}

const _EquityCurve = memo(function EquityCurve() {
  const { data, loading } = useEquityCurve();

  if (loading && data.points.length === 0) {
    return <Panel><div style={{ color: "#64748B", fontSize: 11, textAlign: "center", padding: 20 }}>Loading equity curve...</div></Panel>;
  }

  const points = data.points;
  if (points.length === 0) {
    return <Panel><div style={{ color: "#64748B", fontSize: 11, textAlign: "center", padding: 20 }}>No equity data</div></Panel>;
  }

  const maxBal = Math.max(...points.map((p) => p.balance), 1);
  const minBal = Math.min(...points.map((p) => p.balance));
  const range = maxBal - minBal || 1;

  return (
    <Panel>
      {/* Latest metrics */}
      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr 1fr", gap: 4, marginBottom: 8 }}>
        <MiniMetric label="Balance" value={fmtMoney(points[points.length - 1]?.balance ?? 0)} color="#F8FAFC" />
        <MiniMetric label="Equity" value={fmtMoney(points[points.length - 1]?.equity ?? 0)} color="#60A5FA" />
        <MiniMetric label="DD" value={`${((points[points.length - 1]?.drawdown ?? 0) * 100).toFixed(1)}%`} color="#EF4444" />
      </div>

      {/* Mini chart (ASCII bar representation) */}
      <div style={{ display: "flex", alignItems: "flex-end", gap: 2, height: 80, padding: "4px 0" }}>
        {points.slice(-40).map((p, i) => {
          const h = ((p.balance - minBal) / range) * 70 + 4;
          return (
            <div key={i} style={{ flex: 1, height: "100%", display: "flex", alignItems: "flex-end" }}>
              <div style={{ width: "100%", height: `${h}px`, background: "#3B82F6", borderRadius: "2px 2px 0 0", minHeight: 3, transition: "height 0.2s" }} />
            </div>
          );
        })}
      </div>

      {/* Benchmark comparison */}
      {points[0]?.benchmark && (
        <div style={{ display: "flex", justifyContent: "space-between", marginTop: 6, padding: "4px 0", borderTop: "1px solid #1E293B", fontSize: 8, fontWeight: 700, color: "#64748B", fontFamily: "'JetBrains Mono', monospace" }}>
          <span>Start: {fmtMoney(points[0].balance)}</span>
          <span>End: {fmtMoney(points[points.length - 1].balance)}</span>
          <span>Return: {((points[points.length - 1].balance / points[0].balance - 1) * 100).toFixed(1)}%</span>
        </div>
      )}
    </Panel>
  );
});

function MiniMetric({ label, value, color }: { label: string; value: string; color: string }) {
  return (
    <div style={{ background: "#050A14", border: "1px solid #1E293B", borderRadius: 6, padding: "4px 8px" }}>
      <div style={{ color: "#64748B", fontSize: 7, fontWeight: 900, textTransform: "uppercase", letterSpacing: "0.06em" }}>{label}</div>
      <div style={{ color, fontSize: 10, fontWeight: 900, fontFamily: "'JetBrains Mono', monospace" }}>{value}</div>
    </div>
  );
}

function Panel({ children }: { children: React.ReactNode }) {
  return (
    <div style={{ background: "#11151C", border: "1px solid #262F3D", borderRadius: 10, padding: "10px 12px", height: "100%", display: "flex", flexDirection: "column" }}>
      <div style={{ color: "#F8FAFC", fontSize: 10, fontWeight: 900, textTransform: "uppercase", letterSpacing: "0.08em", marginBottom: 6 }}>Equity Curve</div>
      {children}
    </div>
  );
}

export default _EquityCurve;

