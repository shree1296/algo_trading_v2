import { memo } from "react";
import { usePortfolioRisk } from "../../hooks/usePortfolioRisk";

function Panel({ children }: { children: React.ReactNode }) {
  return (
    <div style={{ background: "#11151C", border: "1px solid #262F3D", borderRadius: 10, padding: "10px 14px" }}>
      <div style={{ color: "#F8FAFC", fontSize: 10, fontWeight: 900, textTransform: "uppercase", letterSpacing: "0.08em", marginBottom: 8 }}>Risk Summary</div>
      {children}
    </div>
  );
}

function Metric({ label, value, color }: { label: string; value: string; color: string }) {
  return (
    <div style={{ background: "#050A14", border: "1px solid #1E293B", borderRadius: 6, padding: "5px 8px" }}>
      <div style={{ color: "#64748B", fontSize: 8, fontWeight: 900, textTransform: "uppercase" }}>{label}</div>
      <div style={{ color, fontSize: 11, fontWeight: 900, fontFamily: "'JetBrains Mono', monospace" }}>{value}</div>
    </div>
  );
}

const _RiskSummaryPanel = memo(function RiskSummaryPanel() {
  const { data, loading } = usePortfolioRisk();

  if (loading && data.netDelta === 0) {
    return <Panel><div style={{ color: "#64748B", fontSize: 11, textAlign: "center", padding: 20 }}>Loading risk...</div></Panel>;
  }

  const heatColor = (v: number | null) => {
    if (v === null) return "#94A3B8";
    if (v > 70) return "#EF4444";
    if (v > 40) return "#F59E0B";
    return "#22C55E";
  };

  const greekColor = (v: number) => {
    if (v > 0) return "#22C55E";
    if (v < 0) return "#EF4444";
    return "#94A3B8";
  };

  return (
    <Panel>
      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr 1fr", gap: 4, marginBottom: 8 }}>
        <Metric label="Portfolio Heat" value={data.portfolioHeat != null ? `${data.portfolioHeat.toFixed(0)}%` : "--"} color={heatColor(data.portfolioHeat)} />
        <Metric label="Exposure" value={data.exposure != null ? `₹${data.exposure.toLocaleString()}` : "--"} color="#F8FAFC" />
        <Metric label="Concentration" value={data.concentrationRisk != null ? `${data.concentrationRisk.toFixed(1)}%` : "--"} color={data.concentrationRisk != null && data.concentrationRisk > 30 ? "#EF4444" : "#22C55E"} />
      </div>

      {/* Greeks */}
      <div style={{ borderTop: "1px solid #1E293B", paddingTop: 8, marginBottom: 8 }}>
        <div style={{ color: "#64748B", fontSize: 8, fontWeight: 900, textTransform: "uppercase", marginBottom: 4 }}>Portfolio Greeks</div>
        <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr 1fr 1fr", gap: 4 }}>
          <Metric label="Net Delta" value={data.netDelta.toFixed(2)} color={greekColor(data.netDelta)} />
          <Metric label="Net Gamma" value={data.netGamma.toFixed(2)} color={greekColor(data.netGamma)} />
          <Metric label="Net Theta" value={data.netTheta.toFixed(2)} color={greekColor(data.netTheta)} />
          <Metric label="Net Vega" value={data.netVega.toFixed(2)} color={greekColor(data.netVega)} />
        </div>
      </div>

      {/* Correlation & Diversification */}
      <div style={{ borderTop: "1px solid #1E293B", paddingTop: 8 }}>
        <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 4 }}>
          <Metric label="Correlation" value={data.correlation != null ? data.correlation.toFixed(2) : "--"} color={data.correlation != null && Math.abs(data.correlation) > 0.7 ? "#EF4444" : "#22C55E"} />
          <Metric label="Diversification" value={data.diversification != null ? `${data.diversification.toFixed(1)}%` : "--"} color={data.diversification != null && data.diversification > 70 ? "#22C55E" : "#F59E0B"} />
        </div>
      </div>
    </Panel>
  );
});

export default _RiskSummaryPanel;
