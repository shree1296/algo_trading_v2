import { memo } from "react";
import { useIVSmile } from "../../hooks/useIVSmile";

const _IVSmilePanel = memo(function IVSmilePanel() {
  const { data, loading } = useIVSmile();

  if (loading && data.currentIv.length === 0) {
    return <Panel><div style={{ color: "#64748B", fontSize: 11, textAlign: "center", padding: 20 }}>Loading IV curve...</div></Panel>;
  }

  return (
    <Panel>
      {/* Summary metrics */}
      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr 1fr", gap: 6, marginBottom: 8 }}>
        <Metric label="ATM IV" value={`${data.atmIv.toFixed(1)}%`} color={data.atmIv > 30 ? "#EF4444" : "#22C55E"} />
        <Metric label="Skew" value={data.skew.toFixed(2)} color={data.skew > 0 ? "#22C55E" : "#EF4444"} />
        <Metric label="Smile" value={data.smile.toFixed(2)} color="#F59E0B" />
      </div>

      {/* IV curve table */}
      <div style={{ display: "grid", gridTemplateColumns: "60px 1fr 1fr", gap: 2, color: "#64748B", fontSize: 8, fontWeight: 900, textTransform: "uppercase", borderBottom: "1px solid #262F3D", paddingBottom: 4, marginBottom: 4 }}>
        <div>Strike</div><div>CE IV</div><div>PE IV</div>
      </div>
      <div style={{ maxHeight: 180, overflowY: "auto" }}>
        {data.currentIv.slice(0, 20).map((pt) => (
          <div key={pt.strike} style={{ display: "grid", gridTemplateColumns: "60px 1fr 1fr", gap: 2, padding: "2px 0", borderBottom: "1px solid #1E293B", fontSize: 10, fontWeight: 700, fontFamily: "'JetBrains Mono', monospace", color: "#E2E8F0" }}>
            <div style={{ color: pt.strike === data.atmIv ? "#F59E0B" : "#E2E8F0" }}>{pt.strike}</div>
            <div style={{ color: pt.ce_iv > 30 ? "#EF4444" : "#3B82F6" }}>{pt.ce_iv.toFixed(1)}%</div>
            <div style={{ color: pt.pe_iv > 30 ? "#EF4444" : "#3B82F6" }}>{pt.pe_iv.toFixed(1)}%</div>
          </div>
        ))}
      </div>

      {/* Term structure */}
      {data.termStructure.length > 0 && (
        <div style={{ marginTop: 8 }}>
          <div style={{ color: "#64748B", fontSize: 8, fontWeight: 900, textTransform: "uppercase", marginBottom: 4 }}>Term Structure</div>
          <div style={{ display: "flex", gap: 6 }}>
            {data.termStructure.map((t) => (
              <div key={t.expiry} style={{ background: "#050A14", border: "1px solid #1E293B", borderRadius: 6, padding: "4px 8px", fontSize: 9, fontWeight: 700 }}>
                <div style={{ color: "#64748B" }}>{t.expiry}</div>
                <div style={{ color: "#F8FAFC" }}>{t.atmIv.toFixed(1)}%</div>
              </div>
            ))}
          </div>
        </div>
      )}
    </Panel>
  );
});

function Metric({ label, value, color }: { label: string; value: string; color: string }) {
  return (
    <div style={{ background: "#050A14", border: "1px solid #1E293B", borderRadius: 6, padding: "6px 8px" }}>
      <div style={{ color: "#64748B", fontSize: 8, fontWeight: 900, textTransform: "uppercase" }}>{label}</div>
      <div style={{ color, fontSize: 12, fontWeight: 900, fontFamily: "'JetBrains Mono', monospace" }}>{value}</div>
    </div>
  );
}

function Panel({ children }: { children: React.ReactNode }) {
  return (
    <div style={{ background: "#11151C", border: "1px solid #262F3D", borderRadius: 10, padding: "10px 12px", height: "100%", display: "flex", flexDirection: "column" }}>
      <div style={{ color: "#F8FAFC", fontSize: 10, fontWeight: 900, textTransform: "uppercase", letterSpacing: "0.08em", marginBottom: 8 }}>IV Smile</div>
      {children}
    </div>
  );
}

export default _IVSmilePanel;
