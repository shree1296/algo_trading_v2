import { memo, useState, useRef, useEffect, useCallback } from "react";
import { useLogs } from "../../hooks/useLogs";

const TABS = [
  { key: "", label: "All" },
  { key: "application", label: "Application" },
  { key: "market", label: "Market Feed" },
  { key: "execution", label: "Execution" },
  { key: "learning", label: "Learning" },
  { key: "broker", label: "Broker" },
  { key: "error", label: "Errors" },
  { key: "warning", label: "Warnings" },
];

function levelColor(level: string): string {
  if (level === "ERROR" || level === "CRITICAL") return "#EF4444";
  if (level === "WARNING" || level === "WARN") return "#F59E0B";
  if (level === "INFO") return "#3B82F6";
  if (level === "DEBUG") return "#64748B";
  return "#64748B";
}

const _LogViewerPanel = memo(function LogViewerPanel() {
  const { data, loading } = useLogs();
  const [activeTab, setActiveTab] = useState("");
  const [search, setSearch] = useState("");
  const [autoScroll, setAutoScroll] = useState(true);
  const [paused, setPaused] = useState(false);
  const scrollRef = useRef<HTMLDivElement>(null);

  const filteredLogs = data.logs.filter((log) => {
    if (activeTab === "error") return log.level === "ERROR" || log.level === "CRITICAL";
    if (activeTab === "warning") return log.level === "WARNING" || log.level === "WARN";
    if (activeTab && !log.component.toLowerCase().includes(activeTab)) return false;
    if (search && !log.message.toLowerCase().includes(search.toLowerCase()) && !log.component.toLowerCase().includes(search.toLowerCase())) return false;
    return true;
  });

  const handleScroll = useCallback(() => {
    if (!scrollRef.current) return;
    const { scrollTop, scrollHeight, clientHeight } = scrollRef.current;
    setAutoScroll(scrollHeight - scrollTop - clientHeight < 50);
  }, []);

  useEffect(() => {
    if (autoScroll && scrollRef.current && !paused) {
      scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
    }
  }, [filteredLogs.length, autoScroll, paused]);

  return (
    <div style={{ background: "#11151C", border: "1px solid #262F3D", borderRadius: 10, padding: "10px 14px" }}>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 8 }}>
        <div style={{ color: "#F8FAFC", fontSize: 10, fontWeight: 900, textTransform: "uppercase", letterSpacing: "0.08em" }}>Log Viewer</div>
        <div style={{ display: "flex", gap: 4 }}>
          <button onClick={() => setPaused(!paused)} style={{ background: paused ? "#1E293B" : "transparent", border: "1px solid #262F3D", color: paused ? "#60A5FA" : "#64748B", borderRadius: 4, padding: "2px 8px", fontSize: 8, fontWeight: 700, cursor: "pointer" }}>
            {paused ? "Resume" : "Pause"}
          </button>
          <span style={{ color: "#64748B", fontSize: 8, fontWeight: 700, fontFamily: "'JetBrains Mono', monospace" }}>
            {data.total} logs
          </span>
        </div>
      </div>

      {/* Search */}
      <input
        placeholder="Search logs..."
        value={search}
        onChange={(e) => setSearch(e.target.value)}
        style={{ background: "#050A14", border: "1px solid #262F3D", borderRadius: 6, padding: "4px 8px", color: "#F8FAFC", fontSize: 10, fontWeight: 700, outline: "none", width: "100%", marginBottom: 6, fontFamily: "'JetBrains Mono', monospace" }}
      />

      {/* Tabs */}
      <div style={{ display: "flex", gap: 3, marginBottom: 6, flexWrap: "wrap" }}>
        {TABS.map((tab) => (
          <button
            key={tab.key}
            onClick={() => setActiveTab(tab.key)}
            style={{
              background: activeTab === tab.key ? "#1E293B" : "transparent",
              border: activeTab === tab.key ? "1px solid #3B82F6" : "1px solid #262F3D",
              color: activeTab === tab.key ? "#60A5FA" : "#94A3B8",
              borderRadius: 4, padding: "2px 8px", cursor: "pointer", fontSize: 8, fontWeight: 700, textTransform: "uppercase",
            }}
          >
            {tab.label}
          </button>
        ))}
      </div>

      {/* Log entries */}
      {loading && filteredLogs.length === 0 ? (
        <div style={{ color: "#64748B", fontSize: 11, textAlign: "center", padding: 20 }}>Loading logs...</div>
      ) : (
        <div ref={scrollRef} onScroll={handleScroll} style={{ maxHeight: 250, overflowY: "auto", fontFamily: "'JetBrains Mono', monospace", fontSize: 9 }}>
          {filteredLogs.length === 0 ? (
            <div style={{ color: "#64748B", textAlign: "center", padding: 20 }}>No matching logs</div>
          ) : (
            filteredLogs.map((log, i) => (
              <div key={i} style={{ display: "grid", gridTemplateColumns: "auto 50px 1fr", gap: 6, padding: "2px 4px", borderBottom: "1px solid #1E293B", alignItems: "center" }}>
                <span style={{ color: "#64748B", fontSize: 8, whiteSpace: "nowrap" }}>
                  {log.timestamp ? new Date(log.timestamp).toLocaleTimeString() : ""}
                </span>
                <span style={{ color: levelColor(log.level), fontSize: 8, fontWeight: 900, textTransform: "uppercase" }}>{log.level}</span>
                <span style={{ color: "#E2E8F0", overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>
                  <span style={{ color: "#3B82F6", marginRight: 4 }}>[{log.component}]</span>
                  {log.message}
                </span>
              </div>
            ))
          )}
        </div>
      )}
    </div>
  );
});

export default _LogViewerPanel;
