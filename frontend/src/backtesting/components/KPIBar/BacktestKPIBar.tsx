import { memo } from "react";
import { useBacktestSummary } from "../../hooks/useBacktestSummary";

function fmtMoney(v: number): string {
  return v.toLocaleString("en-IN", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
}

function fmtPct(v: number): string {
  return `${v.toFixed(2)}%`;
}

const _BacktestKPIBar = memo(function BacktestKPIBar() {
  const { data, loading } = useBacktestSummary();

  const items = [
    { label: "Net Profit", value: loading ? "--" : fmtMoney(data.netProfit), color: data.netProfit >= 0 ? "#22C55E" : "#EF4444" },
    { label: "CAGR", value: loading ? "--" : fmtPct(data.cagr), color: data.cagr > 20 ? "#22C55E" : "#F59E0B" },
    { label: "Win Rate", value: loading ? "--" : fmtPct(data.winRate), color: data.winRate > 65 ? "#22C55E" : "#F59E0B" },
    { label: "Max DD", value: loading ? "--" : fmtPct(data.maxDrawdown), color: data.maxDrawdown < 10 ? "#22C55E" : "#EF4444" },
    { label: "Sharpe", value: loading ? "--" : data.sharpe.toFixed(2), color: data.sharpe > 2 ? "#22C55E" : data.sharpe > 1 ? "#F59E0B" : "#EF4444" },
    { label: "Profit Factor", value: loading ? "--" : data.profitFactor.toFixed(2), color: data.profitFactor > 2 ? "#22C55E" : data.profitFactor > 1.2 ? "#F59E0B" : "#EF4444" },
    { label: "Trades", value: loading ? "--" : String(data.totalTrades), color: "#60A5FA" },
    { label: "Expectancy", value: loading ? "--" : fmtMoney(data.expectancy), color: data.expectancy > 0 ? "#22C55E" : "#EF4444" },
  ];

  return (
    <div style={{ display: "grid", gridTemplateColumns: "repeat(8, 1fr)", gap: 6, padding: "8px 0" }}>
      {items.map((item) => (
        <div key={item.label} style={{ background: "#11151C", border: "1px solid #262F3D", borderRadius: 8, padding: "8px 10px", display: "flex", flexDirection: "column", gap: 2 }}>
          <div style={{ color: "#64748B", fontSize: 8, fontWeight: 900, textTransform: "uppercase", letterSpacing: "0.08em" }}>{item.label}</div>
          <div style={{ color: item.color, fontSize: 14, fontWeight: 900, lineHeight: 1.1, fontFamily: "'JetBrains Mono', monospace" }}>{item.value}</div>
        </div>
      ))}
    </div>
  );
});

export default _BacktestKPIBar;

