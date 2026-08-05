import React, { memo, useState, useMemo } from "react";
import { useIndustryRanking } from "../../hooks/useIndustryRanking";

const ratingColor: Record<string, string> = {
  A: "#22C55E", B: "#3B82F6", C: "#F59E0B", D: "#EF4444", E: "#EF4444",
};

const IndustryRanking: React.FC = memo(() => {
  const { industries, loading, error } = useIndustryRanking();
  const [search, setSearch] = useState("");
  const [sortKey, setSortKey] = useState<keyof typeof industries[0]>("rs");
  const [sortAsc, setSortAsc] = useState(false);
  const [page, setPage] = useState(0);
  const pageSize = 25;

  const filtered = useMemo(() => {
    let data = industries;
    if (search) data = data.filter((i) => i.industry.toLowerCase().includes(search.toLowerCase()));
    return [...data].sort((a, b) => {
      const aV = a[sortKey] ?? 0;
      const bV = b[sortKey] ?? 0;
      return sortAsc ? (aV > bV ? 1 : -1) : aV < bV ? 1 : -1;
    });
  }, [industries, search, sortKey, sortAsc]);

  const paginated = useMemo(() => filtered.slice(page * pageSize, (page + 1) * pageSize), [filtered, page]);
  const totalPages = Math.ceil(filtered.length / pageSize);

  const handleSort = (key: typeof sortKey) => {
    if (key === sortKey) setSortAsc(!sortAsc);
    else { setSortKey(key); setSortAsc(false); }
    setPage(0);
  };

  if (error) {
    return (
      <section style={{ background: "#11151C", border: "1px solid #262F3D", borderRadius: 16, padding: 14 }}>
        <div style={{ color: "#EF4444", fontSize: 11, fontWeight: 700 }}>Industry ranking unavailable</div>
      </section>
    );
  }

  const thStyle: React.CSSProperties = { textAlign: "right", padding: "6px 4px", cursor: "pointer", fontSize: 8, fontWeight: 700, textTransform: "uppercase", color: "#64748B", borderBottom: "1px solid #1E293B" };
  const thLeft: React.CSSProperties = { ...thStyle, textAlign: "left", cursor: "default" };

  return (
    <section style={{ background: "#11151C", border: "1px solid #262F3D", borderRadius: 16, padding: 14, display: "flex", flexDirection: "column" }}>
      <header style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 8, flexShrink: 0 }}>
        <span style={{ fontSize: 10, fontWeight: 900, color: "#F8FAFC", textTransform: "uppercase", letterSpacing: "0.08em" }}>
          Industry Ranking
        </span>
        <input
          type="text"
          placeholder="Search..."
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          style={{
            background: "#050A14", border: "1px solid #1E293B", borderRadius: 6, color: "#F8FAFC",
            fontSize: 10, padding: "4px 8px", width: 120, outline: "none",
          }}
        />
      </header>

      <div style={{ overflow: "auto", maxHeight: 500 }}>
        <table style={{ width: "100%", borderCollapse: "collapse", fontSize: 10 }}>
          <thead>
            <tr>
              <th style={{ ...thLeft }}>Industry</th>
              <th style={thStyle} onClick={() => handleSort("marketCap")}>Mkt Cap</th>
              <th style={thStyle} onClick={() => handleSort("dailyPercent")}>Day %</th>
              <th style={thStyle} onClick={() => handleSort("weeklyPercent")}>Wk %</th>
              <th style={thStyle} onClick={() => handleSort("monthlyPercent")}>Mo %</th>
              <th style={thStyle} onClick={() => handleSort("rs")}>RS</th>
              <th style={thStyle} onClick={() => handleSort("momentum")}>Mom.</th>
              <th style={thStyle} onClick={() => handleSort("breadth")}>Breadth</th>
              <th style={thStyle} onClick={() => handleSort("moneyFlow")}>Flow</th>
              <th style={{ ...thStyle, cursor: "default" }}>Trend</th>
              <th style={{ ...thStyle, cursor: "default" }}>Rating</th>
            </tr>
          </thead>
          <tbody>
            {loading ? (
              <tr><td colSpan={11} style={{ textAlign: "center", padding: 20, color: "#64748B", fontWeight: 700 }}>Loading...</td></tr>
            ) : paginated.length === 0 ? (
              <tr><td colSpan={11} style={{ textAlign: "center", padding: 20, color: "#64748B", fontWeight: 700 }}>No data</td></tr>
            ) : (
              paginated.map((ind) => (
                <tr key={ind.industry} style={{ borderBottom: "1px solid #111827", color: "#E2E8F0" }}>
                  <td style={{ padding: "4px", fontWeight: 700, textAlign: "left" }}>{ind.industry}</td>
                  <td style={{ padding: "4px", textAlign: "right", fontWeight: 700 }}>{ind.marketCap != null ? `${(ind.marketCap / 1e7).toFixed(1)}Cr` : "--"}</td>
                  <td style={{ padding: "4px", textAlign: "right", fontWeight: 700, color: ind.dailyPercent >= 0 ? "#22C55E" : "#EF4444" }}>{ind.dailyPercent >= 0 ? "+" : ""}{ind.dailyPercent.toFixed(1)}%</td>
                  <td style={{ padding: "4px", textAlign: "right", fontWeight: 700, color: ind.weeklyPercent >= 0 ? "#22C55E" : "#EF4444" }}>{ind.weeklyPercent >= 0 ? "+" : ""}{ind.weeklyPercent.toFixed(1)}%</td>
                  <td style={{ padding: "4px", textAlign: "right", fontWeight: 700, color: ind.monthlyPercent >= 0 ? "#22C55E" : "#EF4444" }}>{ind.monthlyPercent >= 0 ? "+" : ""}{ind.monthlyPercent.toFixed(1)}%</td>
                  <td style={{ padding: "4px", textAlign: "right", fontWeight: 700, color: ind.rs >= 50 ? "#22C55E" : "#EF4444" }}>{ind.rs.toFixed(1)}</td>
                  <td style={{ padding: "4px", textAlign: "right", fontWeight: 700, color: ind.momentum >= 0 ? "#22C55E" : "#EF4444" }}>{ind.momentum >= 0 ? "+" : ""}{ind.momentum.toFixed(1)}%</td>
                  <td style={{ padding: "4px", textAlign: "right", fontWeight: 700, color: ind.breadth >= 0.5 ? "#22C55E" : "#EF4444" }}>{ind.breadth.toFixed(2)}</td>
                  <td style={{ padding: "4px", textAlign: "right", fontWeight: 700, color: ind.moneyFlow >= 0 ? "#22C55E" : "#EF4444" }}>{ind.moneyFlow >= 0 ? "+" : ""}{ind.moneyFlow.toLocaleString()}</td>
                  <td style={{ padding: "4px", textAlign: "center", fontWeight: 700, color: ind.trend === "Up" ? "#22C55E" : ind.trend === "Down" ? "#EF4444" : "#F59E0B" }}>{ind.trend === "Up" ? "↑" : ind.trend === "Down" ? "↓" : "→"}</td>
                  <td style={{ padding: "4px", textAlign: "center", fontWeight: 900, color: ratingColor[ind.rating] ?? "#94A3B8" }}>{ind.rating}</td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>

      {/* Pagination */}
      {totalPages > 1 && (
        <div style={{ display: "flex", justifyContent: "center", gap: 4, marginTop: 8, flexShrink: 0 }}>
          <button onClick={() => setPage(Math.max(0, page - 1))} disabled={page === 0} style={pageBtnStyle}>←</button>
          <span style={{ color: "#94A3B8", fontSize: 10, fontWeight: 700, padding: "4px 8px" }}>{page + 1} / {totalPages}</span>
          <button onClick={() => setPage(Math.min(totalPages - 1, page + 1))} disabled={page >= totalPages - 1} style={pageBtnStyle}>→</button>
        </div>
      )}
    </section>
  );
});

const pageBtnStyle: React.CSSProperties = {
  background: "#0B1220", border: "1px solid #1E293B", borderRadius: 6,
  color: "#F8FAFC", fontSize: 10, fontWeight: 700, padding: "4px 10px",
  cursor: "pointer",
};

IndustryRanking.displayName = "IndustryRanking";

export default IndustryRanking;
