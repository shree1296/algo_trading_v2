import { memo } from "react";
import { useGreeks } from "../../hooks/useGreeks";

const _GreeksPanel = memo(function GreeksPanel() {
  const { data, loading } = useGreeks();

  if (loading && data.greeks.length === 0) {
    return <Panel><div style={{ color: "#64748B", fontSize: 11, textAlign: "center", padding: 20 }}>Loading Greeks...</div></Panel>;
  }

  return (
    <Panel>
      <div style={{ display: "grid", gridTemplateColumns: "60px repeat(9, 1fr)", gap: 2, fontSize: 8, fontWeight: 900, color: "#64748B", textTransform: "uppercase", letterSpacing: "0.04em", borderBottom: "1px solid #262F3D", paddingBottom: 4, marginBottom: 4 }}>
        <div>Strike</div>
        <div>CE δ</div><div>CE γ</div><div>CE θ</div><div>CE ν</div>
        <div>PE δ</div><div>PE γ</div><div>PE θ</div><div>PE ν</div>
      </div>
      <div style={{ maxHeight: 280, overflowY: "auto" }}>
        {data.greeks.slice(0, 30).map((g) => (
          <div key={g.strike} style={{ display: "grid", gridTemplateColumns: "60px repeat(9, 1fr)", gap: 2, padding: "3px 0", borderBottom: "1px solid #1E293B", fontSize: 10, fontWeight: 700, fontFamily: "'JetBrains Mono', monospace", color: "#E2E8F0" }}>
            <div style={{ color: "#F59E0B", fontWeight: 900 }}>{g.strike}</div>
            <GreekVal v={g.ce_delta} />
            <GreekVal v={g.ce_gamma} />
            <GreekVal v={g.ce_theta} isNeg />
            <GreekVal v={g.ce_vega} />
            <GreekVal v={g.pe_delta} isNeg />
            <GreekVal v={g.pe_gamma} />
            <GreekVal v={g.pe_theta} isNeg />
            <GreekVal v={g.pe_vega} />
          </div>
        ))}
      </div>
    </Panel>
  );
});

function GreekVal({ v, isNeg }: { v: number; isNeg?: boolean }) {
  const color = isNeg && v < 0 ? "#EF4444" : "#22C55E";
  return <div style={{ color }}>{v.toFixed(4)}</div>;
}

function Panel({ children }: { children: React.ReactNode }) {
  return (
    <div style={{ background: "#11151C", border: "1px solid #262F3D", borderRadius: 10, padding: "10px 12px", height: "100%", display: "flex", flexDirection: "column" }}>
      <div style={{ color: "#F8FAFC", fontSize: 10, fontWeight: 900, textTransform: "uppercase", letterSpacing: "0.08em", marginBottom: 8 }}>Greeks</div>
      {children}
    </div>
  );
}

export default _GreeksPanel;
