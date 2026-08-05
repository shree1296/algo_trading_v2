import { memo, useMemo } from "react";
import { useOptionChain } from "../../hooks/useOptionChain";

const _OptionChainPanel = memo(function OptionChainPanel() {
  const { data, loading } = useOptionChain();

  const rows = useMemo(() => data.chain ?? [], [data.chain]);

  const headerStyle: React.CSSProperties = {
    position: "sticky", top: 0, zIndex: 2, background: "#0B1220",
    borderBottom: "1px solid #262F3D", padding: "6px 4px",
    color: "#64748B", fontSize: 8, fontWeight: 900,
    textTransform: "uppercase", letterSpacing: "0.06em", whiteSpace: "nowrap",
  };

  const cellStyle = (row: typeof rows[0], field: string): React.CSSProperties => ({
    padding: "3px 4px",
    fontSize: 10,
    fontWeight: 700,
    fontFamily: "'JetBrains Mono', monospace",
    color: row.isAtm ? "#F59E0B" : "#E2E8F0",
    background: row.isAtm ? "#1E293B" : "transparent",
    textAlign: "right" as const,
    borderRight: row.isAtm ? "2px solid #F59E0B" : "1px solid #1E293B",
  });

  const cols = 11; // CE: OI, OI Chg, Vol, IV, LTP | Strike | PE: LTP, IV, Vol, OI Chg, OI

  if (loading && rows.length === 0) {
    return <div style={{ padding: 30, color: "#64748B", fontSize: 12, textAlign: "center" }}>Loading chain...</div>;
  }

  return (
    <div style={{ background: "#11151C", border: "1px solid #262F3D", borderRadius: 10, overflow: "hidden", display: "flex", flexDirection: "column", height: "100%" }}>
      {/* Header */}
      <div style={{ display: "grid", gridTemplateColumns: `repeat(${cols}, 1fr) 60px repeat(${cols}, 1fr)`, ...headerStyle }}>
        <div>CE OI</div><div>ΔOI</div><div>Vol</div><div>IV</div><div>LTP</div>
        <div style={{ gridColumn: "span 1" }}>Strike</div>
        <div>LTP</div><div>IV</div><div>Vol</div><div>ΔOI</div><div>PE OI</div>
      </div>

      <div style={{ flex: 1, overflowY: "auto" }}>
        {rows.map((row) => (
          <div key={row.strike} style={{ display: "grid", gridTemplateColumns: `repeat(${cols}, 1fr) 60px repeat(${cols}, 1fr)`, borderBottom: "1px solid #1E293B" }}>
            {/* CALL side */}
            <div style={cellStyle(row, "ce_oi")}>{row.ce_oi.toLocaleString()}</div>
            <div style={{ ...cellStyle(row, "ce_oi_change"), color: row.ce_oi_change >= 0 ? "#22C55E" : "#EF4444" }}>{row.ce_oi_change >= 0 ? "+" : ""}{row.ce_oi_change.toLocaleString()}</div>
            <div style={cellStyle(row, "ce_volume")}>{row.ce_volume.toLocaleString()}</div>
            <div style={{ ...cellStyle(row, "ce_iv"), color: row.ce_iv > 30 ? "#EF4444" : "#3B82F6" }}>{row.ce_iv.toFixed(1)}%</div>
            <div style={cellStyle(row, "ce_ltp")}>{row.ce_ltp.toFixed(2)}</div>

            {/* Strike (center) */}
            <div style={{ ...cellStyle(row, "strike"), background: row.isAtm ? "#1E293B" : row.isItm ? "#22C55E0A" : row.isOtm ? "#EF44440A" : "transparent", color: row.isAtm ? "#F59E0B" : "#F8FAFC", fontWeight: 900, textAlign: "center" }}>
              {row.strike}
              {row.isAtm ? <span style={{ color: "#F59E0B", marginLeft: 2, fontSize: 8 }}>▲</span> : null}
            </div>

            {/* PUT side */}
            <div style={cellStyle(row, "pe_ltp")}>{row.pe_ltp.toFixed(2)}</div>
            <div style={{ ...cellStyle(row, "pe_iv"), color: row.pe_iv > 30 ? "#EF4444" : "#3B82F6" }}>{row.pe_iv.toFixed(1)}%</div>
            <div style={cellStyle(row, "pe_volume")}>{row.pe_volume.toLocaleString()}</div>
            <div style={{ ...cellStyle(row, "pe_oi_change"), color: row.pe_oi_change >= 0 ? "#22C55E" : "#EF4444" }}>{row.pe_oi_change >= 0 ? "+" : ""}{row.pe_oi_change.toLocaleString()}</div>
            <div style={cellStyle(row, "pe_oi")}>{row.pe_oi.toLocaleString()}</div>
          </div>
        ))}
      </div>
    </div>
  );
});

export default _OptionChainPanel;
