import { memo } from "react";
import { useChainSummary } from "../../hooks/useChainSummary";

function fmtMoney(v: number): string {
  return v.toLocaleString("en-IN", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
}

function fmtPct(v: number): string {
  return `${v.toFixed(2)}`;
}

const _ChainKPIBar = memo(function ChainKPIBar() {
  const { data, loading } = useChainSummary();

  const items = [
    { label: "Spot", value: loading ? "--" : fmtMoney(data.spot), color: "#F8FAFC" },
    { label: "ATM", value: loading ? "--" : fmtMoney(data.atm), color: "#F59E0B" },
    { label: "PCR", value: loading ? "--" : fmtPct(data.pcr), color: "#3B82F6" },
    { label: "Max Pain", value: loading ? "--" : fmtMoney(data.maxPain), color: "#A855F7" },
    { label: "IV", value: loading ? "--" : `${fmtPct(data.iv)}%`, color: data.iv > 30 ? "#EF4444" : "#22C55E" },
    { label: "Bias", value: loading ? "--" : data.marketBias || "---", color: data.marketBias === "Bullish" ? "#22C55E" : data.marketBias === "Bearish" ? "#EF4444" : "#94A3B8" },
    { label: "OI Trend", value: loading ? "--" : data.oiTrend || "---", color: data.oiTrend === "Rising" ? "#22C55E" : data.oiTrend === "Falling" ? "#EF4444" : "#94A3B8" },
    { label: "Gamma Bias", value: loading ? "--" : data.gammaBias || "---", color: data.gammaBias === "Positive" ? "#22C55E" : data.gammaBias === "Negative" ? "#EF4444" : "#94A3B8" },
    { label: "Volume", value: loading ? "--" : data.volume.toLocaleString(), color: "#F8FAFC" },
    { label: "P/C Vol", value: loading ? "--" : fmtPct(data.putCallVolume), color: "#3B82F6" },
  ];

  return (
    <div style={{ display: "grid", gridTemplateColumns: "repeat(10, 1fr)", gap: 6, padding: "8px 0" }}>
      {items.map((item) => (
        <div key={item.label} style={{ background: "#11151C", border: "1px solid #262F3D", borderRadius: 8, padding: "8px 10px", display: "flex", flexDirection: "column", gap: 2 }}>
          <div style={{ color: "#64748B", fontSize: 8, fontWeight: 900, textTransform: "uppercase", letterSpacing: "0.08em" }}>{item.label}</div>
          <div style={{ color: item.color, fontSize: 14, fontWeight: 900, lineHeight: 1.1, fontFamily: "'JetBrains Mono', monospace" }}>{item.value}</div>
        </div>
      ))}
    </div>
  );
});

export default _ChainKPIBar;
