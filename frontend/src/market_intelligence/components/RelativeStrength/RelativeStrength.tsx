import React, { memo, useState, useMemo } from "react";
import { useRelativeStrength } from "../../hooks/useRelativeStrength";

const RelativeStrength: React.FC = memo(() => {
  const { items, loading, error } = useRelativeStrength();
  const [search, setSearch] = useState("");
  const [sortKey, setSortKey] = useState<keyof typeof items[0]>("rank");
  const [sortAsc, setSortAsc] = useState(false); // default desc by rank = best first

  const filtered = useMemo(() => {
    let data = items;
    if (search) {
      data = data.filter((i) => i.industry.toLowerCase().includes(search.toLowerCase()));
    }
    return [...data].sort((a, b) => {
      const aV = a[sortKey] ?? 0;
      const bV = b[sortKey] ?? 0;
      return sortAsc ? (aV > bV ? 1 : -1) : aV < bV ? 1 : -1;
    });
  }, [items, search, sortKey, sortAsc]);

  const handleSort = (key: typeof sortKey) => {
    if (key === sortKey) setSortAsc(!sortAsc);
    else { setSortKey(key); setSortAsc(false); }
  };

  const colSorter = (key: typeof sortKey) => ({
    style: { cursor: "pointer" } as React.CSSProperties,
    onClick: () => handleSort(key),
  });

  if (error) {
    return (
      <section style={{ background: "#11151C", border: "1px solid #262F3D", borderRadius: 16, padding: 14 }}>
        <div style={{ color: "#EF4444", fontSize: 11, fontWeight: 700 }}>Relative strength unavailable</div>
      </section>
    );
  }

  return (
    <section style={{ background: "#11151C", border: "1px solid #262F3D", borderRadius: 16, padding: 14, display: "flex", flexDirection: "column" }}>
      <header style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 8, flexShrink: 0 }}>
        <span style={{ fontSize: 10, fontWeight: 900, color: "#F8FAFC", textTransform: "uppercase", letterSpacing: "0.08em" }}>
          Industry Relative Strength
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

      <div style={{ overflow: "auto", maxHeight: 400 }}>
        <table style={{ width: "100%", borderCollapse: "collapse", fontSize: 10 }}>
          <thead>
            <tr style={{ color: "#64748B", fontWeight: 700, textTransform: "uppercase", fontSize: 8, borderBottom: "1px solid #1E293B" }}>
              <th style={{ textAlign: "left", padding: "6px 4px", cursor: "pointer" }} onClick={() => handleSort("rank")}>#</th>
              <th style={{ textAlign: "left", padding: "6px 4px" }}>Industry</th>
              <th style={{ textAlign: "right", padding: "6px 4px", cursor: "pointer" }} onClick={() => handleSort("strength")}>Strength</th>
              <th style={{ textAlign: "right", padding: "6px 4px", cursor: "pointer" }} onClick={() => handleSort("momentum")}>Mom.</th>
              <th style={{ textAlign: "right", padding: "6px 4px", cursor: "pointer" }} onClick={() => handleSort("score")}>Score</th>
            </tr>
          </thead>
          <tbody>
            {loading ? (
              <tr><td colSpan={5} style={{ textAlign: "center", padding: 20, color: "#64748B", fontWeight: 700 }}>Loading...</td></tr>
            ) : filtered.length === 0 ? (
              <tr><td colSpan={5} style={{ textAlign: "center", padding: 20, color: "#64748B", fontWeight: 700 }}>No data</td></tr>
            ) : (
              filtered.slice(0, 50).map((item) => (
                <tr key={item.industry} style={{ borderBottom: "1px solid #111827", color: "#E2E8F0" }}>
                  <td style={{ padding: "5px 4px", color: "#64748B", fontWeight: 700 }}>{item.rank}</td>
                  <td style={{ padding: "5px 4px", fontWeight: 700 }}>{item.industry}</td>
                  <td style={{ padding: "5px 4px", textAlign: "right", fontWeight: 700, color: item.strength >= 50 ? "#22C55E" : "#EF4444" }}>{item.strength.toFixed(1)}%</td>
                  <td style={{ padding: "5px 4px", textAlign: "right", fontWeight: 700, color: item.momentum >= 0 ? "#22C55E" : "#EF4444" }}>{item.momentum >= 0 ? "+" : ""}{item.momentum.toFixed(1)}%</td>
                  <td style={{ padding: "5px 4px", textAlign: "right", fontWeight: 900, color: item.score >= 70 ? "#22C55E" : item.score >= 40 ? "#F59E0B" : "#EF4444" }}>{item.score.toFixed(0)}</td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>
    </section>
  );
});
RelativeStrength.displayName = "RelativeStrength";

export default RelativeStrength;
