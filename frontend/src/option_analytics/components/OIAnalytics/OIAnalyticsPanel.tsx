import { memo, type ReactNode } from "react";
import { useOIAnalytics } from "../../hooks/useOIAnalytics";

// ── Helper components (defined before memo to avoid hoisting issues) ──

function Metric({ label, value, color = "#F8FAFC" }: { label: string; value: string; color?: string }) {
  return (
    <div style={{ background: "#050A14", border: "1px solid #1E293B", borderRadius: 6, padding: "5px 8px" }}>
      <div style={{ color: "#64748B", fontSize: 8, fontWeight: 900, textTransform: "uppercase" }}>{label}</div>
      <div style={{ color, fontSize: 11, fontWeight: 900, fontFamily: "'JetBrains Mono', monospace" }}>{value}</div>
    </div>
  );
}

function ChangeBox({ label, value, color }: { label: string; value: string; color: string }) {
  return (
    <div style={{ background: `${color}11`, border: `1px solid ${color}33`, borderRadius: 6, padding: "5px 8px", textAlign: "center" }}>
      <div style={{ color: "#64748B", fontSize: 8, fontWeight: 900, textTransform: "uppercase", letterSpacing: "0.04em" }}>{label}</div>
      <div style={{ color, fontSize: 10, fontWeight: 900 }}>{value || "--"}</div>
    </div>
  );
}

function Panel({ children }: { children: ReactNode }) {
  return (
    <div style={{ background: "#11151C", border: "1px solid #262F3D", borderRadius: 10, padding: "10px 12px", height: "100%", display: "flex", flexDirection: "column" }}>
      <div style={{ color: "#F8FAFC", fontSize: 10, fontWeight: 900, textTransform: "uppercase", letterSpacing: "0.08em", marginBottom: 8 }}>OI Analytics</div>
      {children}
    </div>
  );
}

// ── Main component ──

const _OIAnalyticsPanel = memo(function OIAnalyticsPanel() {
  const { data, loading } = useOIAnalytics();

  if (loading && !data.highestCallOi) {
    return <Panel><div style={{ color: "#64748B", fontSize: 11, textAlign: "center", padding: 20 }}>Loading OI analytics...</div></Panel>;
  }

  const maxOi = Math.max(data.highestCallOi, data.highestPutOi, 1);

  return (
    <Panel>
      {/* Summary metrics */}
      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 4, marginBottom: 8 }}>
        <div style={{ background: "#050A14", border: "1px solid #1E293B", borderRadius: 6, padding: "5px 8px" }}>
          <div style={{ color: "#22C55E", fontSize: 8, fontWeight: 900, textTransform: "uppercase" }}>Highest Call OI</div>
          <div style={{ color: "#F8FAFC", fontSize: 11, fontWeight: 900 }}>{data.highestCallOi.toLocaleString()} @ {data.highestCallOiStrike}</div>
        </div>
        <div style={{ background: "#050A14", border: "1px solid #1E293B", borderRadius: 6, padding: "5px 8px" }}>
          <div style={{ color: "#EF4444", fontSize: 8, fontWeight: 900, textTransform: "uppercase" }}>Highest Put OI</div>
          <div style={{ color: "#F8FAFC", fontSize: 11, fontWeight: 900 }}>{data.highestPutOi.toLocaleString()} @ {data.highestPutOiStrike}</div>
        </div>
        <Metric label="OI Concentration" value={`${data.oiConcentration.toFixed(1)}%`} />
        <Metric label="Support" value={data.support.toLocaleString()} />
        <Metric label="Resistance" value={data.resistance.toLocaleString()} />
      </div>

      {/* OI change analysis */}
      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr 1fr", gap: 4, marginBottom: 8 }}>
        <ChangeBox label="Writing" value={data.writing} color="#EF4444" />
        <ChangeBox label="Unwinding" value={data.unwinding} color="#F59E0B" />
        <ChangeBox label="Fresh Build-up" value={data.freshBuildUp} color="#22C55E" />
      </div>

      {/* Strike ranking bars */}
      <div style={{ color: "#64748B", fontSize: 8, fontWeight: 900, textTransform: "uppercase", marginBottom: 4 }}>Strike Ranking</div>
      <div style={{ maxHeight: 160, overflowY: "auto" }}>
        {data.strikeRanking.slice(0, 12).map((s) => (
          <div key={s.strike} style={{ marginBottom: 3 }}>
            <div style={{ display: "flex", justifyContent: "space-between", fontSize: 9, fontWeight: 700, color: "#94A3B8", marginBottom: 1 }}>
              <span>{s.strike}</span>
              <span>CE: {s.callOi.toLocaleString()} / PE: {s.putOi.toLocaleString()}</span>
            </div>
            <div style={{ display: "flex", gap: 2, height: 8 }}>
              <div style={{ width: `${(s.callOi / maxOi) * 50}%`, background: "#22C55E", borderRadius: 2, transition: "width 0.3s" }} />
              <div style={{ width: `${(s.putOi / maxOi) * 50}%`, background: "#EF4444", borderRadius: 2, transition: "width 0.3s" }} />
            </div>
          </div>
        ))}
      </div>
    </Panel>
  );
});

export default _OIAnalyticsPanel;
