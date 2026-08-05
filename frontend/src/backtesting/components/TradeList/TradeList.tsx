import { memo, useMemo, useState } from "react";
import { useBacktestTrades } from "../../hooks/useBacktestTrades";
import { useBacktestContext } from "../../providers/BacktestProvider";

const _TradeList = memo(function TradeList() {
  const { data, loading } = useBacktestTrades();
  const { selectedTradeNo, setSelectedTradeNo } = useBacktestContext();
  const [search, setSearch] = useState("");
  const [sortField, setSortField] = useState<string>("tradeNo");
  const [sortDir, setSortDir] = useState<"asc" | "desc">("asc");

  const filtered = useMemo(() => {
    let items = data.trades;
    if (search) items = items.filter((t) => t.instrument.toLowerCase().includes(search.toLowerCase()) || t.direction.toLowerCase().includes(search.toLowerCase()) || t.exitReason.toLowerCase().includes(search.toLowerCase()));
    return [...items].sort((a, b) => {
      const av = a[sortField as keyof typeof a] ?? 0;
      const bv = b[sortField as keyof typeof b] ?? 0;
      if (typeof av === "number" && typeof bv === "number") return sortDir === "asc" ? av - bv : bv - av;
      return sortDir === "asc" ? String(av).localeCompare(String(bv)) : String(bv).localeCompare(String(av));
    });
  }, [data.trades, search, sortField, sortDir]);

  const toggleSort = (field: string) => {
    if (sortField === field) setSortDir((d) => (d === "asc" ? "desc" : "asc"));
    else { setSortField(field); setSortDir("asc"); }
  };

  const headerCell = (label: string, field: string) => (
    <div onClick={() => toggleSort(field)} style={{ cursor: "pointer", color: sortField === field ? "#60A5FA" : "#64748B", fontSize: 8, fontWeight: 900, textTransform: "uppercase", letterSpacing: "0.06em", whiteSpace: "nowrap", userSelect: "none" }}>
      {label} {sortField === field ? (sortDir === "asc" ? "▲" : "▼") : ""}
    </div>
  );

  if (loading && data.trades.length === 0) {
    return <Panel><div style={{ color: "#64748B", fontSize: 11, textAlign: "center", padding: 20 }}>Loading trades...</div></Panel>;
  }

  return (
    <Panel>
      {/* Search */}
      <input
        placeholder="Search trades..."
        value={search}
        onChange={(e) => setSearch(e.target.value)}
        style={{ width: "100%", background: "#050A14", border: "1px solid #262F3D", borderRadius: 6, padding: "6px 8px", color: "#F8FAFC", fontSize: 10, fontWeight: 700, outline: "none", marginBottom: 6 }}
      />
      <div style={{ color: "#64748B", fontSize: 9, fontWeight: 700, marginBottom: 4 }}>{data.total} trades</div>

      {/* Virtualized-like container with max-height */}
      <div style={{ maxHeight: 280, overflowY: "auto" }}>
        <div style={{ display: "grid", gridTemplateColumns: "40px 60px 70px 50px 80px 80px 60px 80px 60px 70px 70px", gap: 2, borderBottom: "1px solid #262F3D", paddingBottom: 4, marginBottom: 2 }}>
          {headerCell("#", "tradeNo")}
          {headerCell("Date", "date")}
          {headerCell("Instr.", "instrument")}
          {headerCell("Dir.", "direction")}
          {headerCell("Entry", "entry")}
          {headerCell("Exit", "exit")}
          {headerCell("Qty", "quantity")}
          {headerCell("PnL", "pnl")}
          {headerCell("Duration", "duration")}
          {headerCell("Signal", "signal")}
          {headerCell("Exit Reason", "exitReason")}
        </div>
        {filtered.map((t) => (
          <div
            key={t.tradeNo}
            onClick={() => setSelectedTradeNo(t.tradeNo)}
            style={{
              display: "grid", gridTemplateColumns: "40px 60px 70px 50px 80px 80px 60px 80px 60px 70px 70px",
              gap: 2, padding: "4px 0", borderBottom: "1px solid #1E293B", cursor: "pointer",
              background: selectedTradeNo === t.tradeNo ? "#1E293B" : "transparent",
              fontSize: 9, fontWeight: 700, fontFamily: "'JetBrains Mono', monospace", color: "#E2E8F0", alignItems: "center",
            }}
          >
            <div style={{ color: "#94A3B8", fontSize: 8 }}>{t.tradeNo}</div>
            <div style={{ color: "#94A3B8", fontSize: 8 }}>{t.date}</div>
            <div style={{ color: "#F8FAFC", fontSize: 8 }}>{t.instrument}</div>
            <div style={{ color: t.direction === "BUY" ? "#22C55E" : "#EF4444" }}>{t.direction}</div>
            <div>{t.entry.toFixed(2)}</div>
            <div>{t.exit.toFixed(2)}</div>
            <div>{t.quantity}</div>
            <div style={{ color: t.pnl >= 0 ? "#22C55E" : "#EF4444" }}>{t.pnl.toFixed(2)}</div>
            <div style={{ color: "#94A3B8", fontSize: 8 }}>{t.duration}</div>
            <div style={{ color: "#60A5FA", fontSize: 8 }}>{t.signal}</div>
            <div style={{ color: "#94A3B8", fontSize: 8 }}>{t.exitReason}</div>
          </div>
        ))}
      </div>
    </Panel>
  );
});

function Panel({ children }: { children: React.ReactNode }) {
  return (
    <div style={{ background: "#11151C", border: "1px solid #262F3D", borderRadius: 10, padding: "10px 12px", height: "100%", display: "flex", flexDirection: "column" }}>
      <div style={{ color: "#F8FAFC", fontSize: 10, fontWeight: 900, textTransform: "uppercase", letterSpacing: "0.08em", marginBottom: 6 }}>Trade List</div>
      {children}
    </div>
  );
}

export default _TradeList;

