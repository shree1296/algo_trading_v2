import React, { memo, useState, useMemo } from "react";
import { useSectorRotation } from "../../hooks/useSectorRotation";

const statusColor: Record<string, string> = {
  Strong: "#22C55E",
  Improving: "#3B82F6",
  Neutral: "#F59E0B",
  Weakening: "#EF4444",
};

const statusArrow: Record<string, string> = {
  Strong: "↑",
  Improving: "↗",
  Neutral: "→",
  Weakening: "↓",
};

const SectorRotation: React.FC = memo(() => {
  const { sectors, loading, error } = useSectorRotation();
  const [search, setSearch] = useState("");
  const [sortKey, setSortKey] = useState<keyof typeof sectors[0]>("rank");
  const [sortAsc, setSortAsc] = useState(true);

  const filtered = useMemo(() => {
    let items = sectors;
    if (search) {
      items = items.filter((s) => s.sector.toLowerCase().includes(search.toLowerCase()));
    }
    return [...items].sort((a, b) => {
      const aV = a[sortKey] ?? 0;
      const bV = b[sortKey] ?? 0;
      return sortAsc ? (aV > bV ? 1 : -1) : aV < bV ? 1 : -1;
    });
  }, [sectors, search, sortKey, sortAsc]);

  const handleSort = (key: typeof sortKey) => {
    if (key === sortKey) setSortAsc(!sortAsc);
    else { setSortKey(key); setSortAsc(true); }
  };

  if (error) {
    return (
      <div style={{ height: "100%", display: "flex", alignItems: "center", justifyContent: "center", color: "#EF4444", fontSize: 11, fontWeight: 700 }}>
        Sector rotation unavailable
      </div>
    );
  }

  return (
    <section style={{ height: "100%", background: "#11151C", border: "1px solid #262F3D", borderRadius: 16, padding: 14, display: "flex", flexDirection: "column", overflow: "hidden" }}>
      <header style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 8, flexShrink: 0 }}>
        <span style={{ fontSize: 10, fontWeight: 900, color: "#F8FAFC", textTransform: "uppercase", letterSpacing: "0.08em" }}>
          Sector Rotation
        </span>
        <input
          type="text"
          placeholder="Search sectors..."
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          style={{
            background: "#050A14", border: "1px solid #1E293B", borderRadius: 6, color: "#F8FAFC",
            fontSize: 10, padding: "4px 8px", width: 120, outline: "none",
          }}
        />
      </header>

      <div style={{ flex: 1, minHeight: 0, overflow: "auto" }}>
        <div style={{ display: "grid", gridTemplateColumns: "24px 1fr 56px 56px 72px", gap: 4, padding: "4px 6px", borderBottom: "1px solid #1E293B", fontSize: 8, fontWeight: 700, color: "#64748B", textTransform: "uppercase" }}>
          <div style={{ cursor: "pointer" }} onClick={() => handleSort("rank")}>#</div>
          <div>Sector</div>
          <div style={{ cursor: "pointer", textAlign: "right" }} onClick={() => handleSort("todayReturn")}>Day %</div>
          <div style={{ cursor: "pointer", textAlign: "right" }} onClick={() => handleSort("momentum")}>Mom.</div>
          <div style={{ textAlign: "center" }}>Status</div>
        </div>

        {loading ? (
          <div style={{ color: "#64748B", fontSize: 10, fontWeight: 700, textAlign: "center", padding: 20 }}>Loading...</div>
        ) : filtered.length === 0 ? (
          <div style={{ color: "#64748B", fontSize: 10, fontWeight: 700, textAlign: "center", padding: 20 }}>No sectors found</div>
        ) : (
          filtered.slice(0, 20).map((s) => (
            <div key={s.sector} style={{ display: "grid", gridTemplateColumns: "24px 1fr 56px 56px 72px", gap: 4, padding: "5px 6px", borderBottom: "1px solid #111827", fontSize: 10, fontWeight: 700, color: "#E2E8F0", alignItems: "center" }}>
              <div style={{ color: "#64748B" }}>{s.rank}</div>
              <div style={{ overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>{s.sector}</div>
              <div style={{ textAlign: "right", color: s.todayReturn >= 0 ? "#22C55E" : "#EF4444" }}>{s.todayReturn >= 0 ? "+" : ""}{s.todayReturn.toFixed(1)}%</div>
              <div style={{ textAlign: "right", color: s.momentum >= 0 ? "#22C55E" : "#EF4444" }}>{s.momentum >= 0 ? "+" : ""}{s.momentum.toFixed(1)}%</div>
              <div style={{ textAlign: "center", color: statusColor[s.status] ?? "#94A3B8" }}>
                {statusArrow[s.status] ?? "—"} {s.status}
              </div>
            </div>
          ))
        )}
      </div>
    </section>
  );
});
SectorRotation.displayName = "SectorRotation";

export default SectorRotation;
