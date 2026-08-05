import React, { memo } from "react";
import { useMoneyFlow } from "../../hooks/useMoneyFlow";

// Runtime-limited fields (FII/DII/institutional/retail/net buyers/sellers) are
// emitted as null when no authoritative data source exists. The frontend only
// renders — it NEVER fabricates values.
const fmtFlow = (v: number | null | undefined): string =>
  v == null ? "--" : v.toLocaleString();

const flowColor = (v: number | null | undefined, negativeColor = "#EF4444"): string => {
  if (v == null) return "#64748B";
  return v >= 0 ? "#22C55E" : negativeColor;
};

const MoneyFlow: React.FC = memo(() => {
  const { moneyFlow, loading, error } = useMoneyFlow();

  if (error) {
    return (
      <div style={{ height: "100%", display: "flex", alignItems: "center", justifyContent: "center", color: "#EF4444", fontSize: 11, fontWeight: 700 }}>
        Money flow unavailable
      </div>
    );
  }

  if (loading && !moneyFlow) {
    return (
      <div style={{ height: "100%", display: "flex", alignItems: "center", justifyContent: "center", color: "#64748B", fontSize: 10, fontWeight: 700 }}>
        Loading money flow...
      </div>
    );
  }

  if (!moneyFlow) {
    return (
      <div style={{ height: "100%", display: "flex", alignItems: "center", justifyContent: "center", color: "#64748B", fontSize: 10, fontWeight: 700 }}>
        No money flow data
      </div>
    );
  }

  return (
    <section style={{ height: "100%", background: "#11151C", border: "1px solid #262F3D", borderRadius: 16, padding: 14, display: "flex", flexDirection: "column", overflow: "hidden" }}>
      <header style={{ fontSize: 10, fontWeight: 900, color: "#F8FAFC", textTransform: "uppercase", letterSpacing: "0.08em", marginBottom: 8, flexShrink: 0 }}>
        Money Flow
      </header>

      {/* Core metrics */}
      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 4, marginBottom: 8, flexShrink: 0 }}>
        <Metric label="Institutional Flow" value={fmtFlow(moneyFlow.institutionalFlow)} color={flowColor(moneyFlow.institutionalFlow)} />
        <Metric label="Retail Flow" value={fmtFlow(moneyFlow.retailFlow)} color={flowColor(moneyFlow.retailFlow)} />
        <Metric label="FII" value={fmtFlow(moneyFlow.fii)} color={flowColor(moneyFlow.fii)} />
        <Metric label="DII" value={fmtFlow(moneyFlow.dii)} color={flowColor(moneyFlow.dii)} />
        <Metric label="Net Buyers" value={fmtFlow(moneyFlow.netBuyers)} color="#22C55E" />
        <Metric label="Net Sellers" value={fmtFlow(moneyFlow.netSellers)} color="#EF4444" />
      </div>

      {/* Volume surge & capital rotation */}
      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 4, marginBottom: 8, flexShrink: 0 }}>
        <Metric label="Volume Surge" value={moneyFlow.volumeSurge > 0 ? `${moneyFlow.volumeSurge.toFixed(1)}x` : "--"} color={moneyFlow.volumeSurge > 1.5 ? "#22C55E" : "#F59E0B"} />
        <Metric label="Capital Rotation" value={moneyFlow.capitalRotation.toLocaleString()} color="#3B82F6" />
      </div>

      {/* Sector flow */}
      <div style={{ flex: 1, minHeight: 0, border: "1px solid #1E293B", borderRadius: 8, overflow: "hidden" }}>
        <div style={{ fontSize: 9, fontWeight: 700, color: "#64748B", textTransform: "uppercase", padding: "6px 8px", borderBottom: "1px solid #1E293B", background: "#0B1220" }}>
          Sector Flow
        </div>
        <div style={{ maxHeight: "100%", overflowY: "auto" }}>
          {moneyFlow.sectorFlow.length === 0 ? (
            <div style={{ color: "#64748B", fontSize: 10, fontWeight: 700, textAlign: "center", padding: 12 }}>No sector flow data</div>
          ) : (
            moneyFlow.sectorFlow.slice(0, 8).map((sf) => (
              <div key={sf.sector} style={{ display: "flex", justifyContent: "space-between", padding: "4px 8px", borderBottom: "1px solid #111827", fontSize: 10, color: "#E2E8F0" }}>
                <span style={{ fontWeight: 700 }}>{sf.sector}</span>
                <span style={{ fontWeight: 900, color: sf.flow >= 0 ? "#22C55E" : "#EF4444" }}>
                  {sf.flow >= 0 ? "+" : ""}{sf.flow.toLocaleString()}
                </span>
              </div>
            ))
          )}
        </div>
      </div>
    </section>
  );
});

const Metric: React.FC<{ label: string; value: string; color?: string }> = memo(({ label, value, color = "#F8FAFC" }) => (
  <div style={{ border: "1px solid #1E293B", borderRadius: 8, background: "#050A14", padding: "6px 8px" }}>
    <div style={{ fontSize: 9, fontWeight: 700, color: "#64748B", textTransform: "uppercase", marginBottom: 2 }}>{label}</div>
    <div style={{ fontSize: 12, fontWeight: 900, color }}>{value}</div>
  </div>
));
Metric.displayName = "MoneyFlowMetric";

MoneyFlow.displayName = "MoneyFlow";

export default MoneyFlow;
