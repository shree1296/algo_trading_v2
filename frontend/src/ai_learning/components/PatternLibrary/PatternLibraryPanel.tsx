import { memo, useMemo, useState } from "react";
import { usePatternLibrary } from "../../hooks/usePatternLibrary";

function LibStatusBadge({ status }: { status: string }) {
  const colors: Record<string, string> = { Promoted: "#22C55E", Active: "#3B82F6", Candidate: "#F59E0B", Retired: "#EF4444", Archived: "#64748B" };
  return <div style={{ color: colors[status] || "#94A3B8", fontSize: 8, fontWeight: 900 }}>{status}</div>;
}

function Panel({ children }: { children: React.ReactNode }) {
  return (
    <div style={{ background: "#11151C", border: "1px solid #262F3D", borderRadius: 10, padding: "10px 12px" }}>
      <div style={{ color: "#F8FAFC", fontSize: 10, fontWeight: 900, textTransform: "uppercase", letterSpacing: "0.08em", marginBottom: 6 }}>Pattern Library</div>
      {children}
    </div>
  );
}

const _PatternLibraryPanel = memo(function PatternLibraryPanel() {
  const { data, loading } = usePatternLibrary();
  const [search, setSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState("All");

  const filtered = useMemo(() => {
    let items = data.patterns;
    if (search) {
      items = items.filter((p) => p.patternName.toLowerCase().includes(search.toLowerCase()));
    }
    if (statusFilter !== "All") {
      items = items.filter((p) => p.status === statusFilter);
    }
    return items;
  }, [data.patterns, search, statusFilter]);

  if (loading && data.patterns.length === 0) {
    return <Panel><div style={{ color: "#64748B", fontSize: 11, textAlign: "center", padding: 20 }}>Loading pattern library...</div></Panel>;
  }

  return (
    <Panel>
      {/* Search & Filter */}
      <div style={{ display: "flex", gap: 6, marginBottom: 8 }}>
        <input
          placeholder="Search patterns..."
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          style={{ flex: 1, background: "#050A14", border: "1px solid #262F3D", borderRadius: 6, padding: "5px 8px", color: "#F8FAFC", fontSize: 10, fontWeight: 700, outline: "none" }}
        />
        <select
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value)}
          style={{ background: "#050A14", border: "1px solid #262F3D", borderRadius: 6, padding: "5px 8px", color: "#F8FAFC", fontSize: 10, fontWeight: 700, outline: "none" }}
        >
          <option value="All">All</option>
          <option value="Promoted">Promoted</option>
          <option value="Active">Active</option>
          <option value="Candidate">Candidate</option>
          <option value="Retired">Retired</option>
        </select>
      </div>

      {/* Total count */}
      <div style={{ color: "#64748B", fontSize: 9, fontWeight: 700, marginBottom: 6 }}>
        {data.totalCount} patterns (page {data.page} of {data.totalPages})
      </div>

      {/* Table */}
      <div style={{ maxHeight: 300, overflowY: "auto" }}>
        <div style={{ display: "grid", gridTemplateColumns: "1fr 70px 70px 60px 60px 60px 50px 70px", gap: 4, color: "#64748B", fontSize: 8, fontWeight: 900, textTransform: "uppercase", borderBottom: "1px solid #262F3D", paddingBottom: 4, marginBottom: 4 }}>
          <div>Pattern</div><div>Category</div><div>Regime</div><div>Occur.</div><div>Acc.</div><div>Conf.</div><div>Ver.</div><div>Status</div>
        </div>
        {filtered.map((p) => (
          <div key={p.patternName} style={{ display: "grid", gridTemplateColumns: "1fr 70px 70px 60px 60px 60px 50px 70px", gap: 4, padding: "4px 0", borderBottom: "1px solid #1E293B", fontSize: 10, fontWeight: 700, fontFamily: "'JetBrains Mono', monospace", color: "#E2E8F0", alignItems: "center" }}>
            <div style={{ color: "#F8FAFC", fontSize: 9 }}>{p.patternName}</div>
            <div style={{ color: "#94A3B8", fontSize: 8 }}>{p.category}</div>
            <div style={{ color: "#94A3B8", fontSize: 8 }}>{p.marketRegime}</div>
            <div style={{ color: "#60A5FA" }}>{p.occurrences}</div>
            <div style={{ color: p.accuracy >= 85 ? "#22C55E" : "#F59E0B" }}>{p.accuracy.toFixed(0)}%</div>
            <div style={{ color: p.confidence >= 85 ? "#22C55E" : "#F59E0B" }}>{p.confidence.toFixed(0)}%</div>
            <div style={{ color: "#64748B" }}>{p.version}</div>
            <LibStatusBadge status={p.status} />
          </div>
        ))}
      </div>
    </Panel>
  );
});

export default _PatternLibraryPanel;
