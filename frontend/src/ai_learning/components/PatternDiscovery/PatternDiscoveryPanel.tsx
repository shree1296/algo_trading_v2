import { memo, useState, useMemo } from "react";
import { usePatternDiscovery } from "../../hooks/usePatternDiscovery";

const _PatternDiscoveryPanel = memo(function PatternDiscoveryPanel() {
  const { data, loading } = usePatternDiscovery();
  const [search, setSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState("All");

  const filtered = useMemo(() => {
    let items = data.patterns;
    if (search) {
      items = items.filter((p) => p.patternName.toLowerCase().includes(search.toLowerCase()));
    }
    if (statusFilter !== "All") {
      items = items.filter((p) => p.currentStatus === statusFilter);
    }
    return items;
  }, [data.patterns, search, statusFilter]);

  if (loading && data.patterns.length === 0) {
    return <Panel><div style={{ color: "#64748B", fontSize: 11, textAlign: "center", padding: 20 }}>Loading pattern discovery...</div></Panel>;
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
          <option value="All">All Status</option>
          <option value="New">New</option>
          <option value="Trending">Trending</option>
          <option value="Pending Promotion">Pending Promotion</option>
        </select>
      </div>

      {/* Table */}
      <div style={{ maxHeight: 320, overflowY: "auto" }}>
        <HeaderRow />
        {filtered.map((p) => (
          <div key={p.patternName} style={{ display: "grid", gridTemplateColumns: "1fr 100px 80px 70px 90px 80px 90px 100px", gap: 4, padding: "4px 0", borderBottom: "1px solid #1E293B", fontSize: 10, fontWeight: 700, fontFamily: "'JetBrains Mono', monospace", color: "#E2E8F0", alignItems: "center" }}>
            <div style={{ color: "#F8FAFC" }}>{p.patternName}</div>
            <div style={{ color: "#64748B", fontSize: 9 }}>{new Date(p.discoveryTime).toLocaleDateString()}</div>
            <div style={{ color: "#60A5FA" }}>{p.occurrences}</div>
            <div style={{ color: p.confidence >= 90 ? "#22C55E" : p.confidence >= 80 ? "#F59E0B" : "#94A3B8" }}>{p.confidence.toFixed(0)}%</div>
            <div style={{ color: "#94A3B8" }}>{p.marketRegime}</div>
            <div style={{ color: "#94A3B8" }}>{p.instrument}</div>
            <div style={{ color: "#94A3B8" }}>{p.strategy}</div>
            <StatusBadge status={p.currentStatus} />
          </div>
        ))}
      </div>
    </Panel>
  );
});

function HeaderRow() {
  const colStyle: React.CSSProperties = { color: "#64748B", fontSize: 8, fontWeight: 900, textTransform: "uppercase", letterSpacing: "0.04em", padding: "4px 0" };
  return (
    <div style={{ display: "grid", gridTemplateColumns: "1fr 100px 80px 70px 90px 80px 90px 100px", gap: 4, borderBottom: "1px solid #262F3D", paddingBottom: 4, marginBottom: 4 }}>
      <div style={colStyle}>Pattern</div><div style={colStyle}>Discovered</div><div style={colStyle}>Occurrences</div><div style={colStyle}>Confidence</div><div style={colStyle}>Regime</div><div style={colStyle}>Instrument</div><div style={colStyle}>Strategy</div><div style={colStyle}>Status</div>
    </div>
  );
}

function StatusBadge({ status }: { status: string }) {
  const colors: Record<string, string> = { "New": "#3B82F6", "Trending": "#22C55E", "Pending Promotion": "#F59E0B" };
  return <div style={{ color: colors[status] || "#94A3B8", fontSize: 9, fontWeight: 900 }}>{status}</div>;
}

function Panel({ children }: { children: React.ReactNode }) {
  return (
    <div style={{ background: "#11151C", border: "1px solid #262F3D", borderRadius: 10, padding: "10px 12px", height: "100%", display: "flex", flexDirection: "column" }}>
      <div style={{ color: "#F8FAFC", fontSize: 10, fontWeight: 900, textTransform: "uppercase", letterSpacing: "0.08em", marginBottom: 6 }}>Pattern Discovery</div>
      {children}
    </div>
  );
}

export default _PatternDiscoveryPanel;
