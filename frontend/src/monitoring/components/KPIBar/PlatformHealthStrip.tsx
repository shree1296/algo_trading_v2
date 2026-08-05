import { memo } from "react";
import { usePlatformHealth } from "../../hooks/usePlatformHealth";

const COLOR_MAP: Record<string, string> = {
  green: "#22C55E", yellow: "#F59E0B", red: "#EF4444", unknown: "#64748B",
};

const _PlatformHealthStrip = memo(function PlatformHealthStrip() {
  const { data, loading } = usePlatformHealth();

  const items = [
    { label: "Overall", value: data.overall.status, color: COLOR_MAP[data.overall.color] || "#64748B", score: data.overall.score },
    { label: "Runtime", value: data.runtime.status, color: COLOR_MAP[data.runtime.color] || "#64748B" },
    { label: "Broker", value: data.broker.status, color: COLOR_MAP[data.broker.color] || "#64748B" },
    { label: "Feed", value: data.feed.status, color: COLOR_MAP[data.feed.color] || "#64748B" },
    { label: "Scheduler", value: data.scheduler.status, color: COLOR_MAP[data.scheduler.color] || "#64748B" },
    { label: "Event Bus", value: data.eventBus.status, color: COLOR_MAP[data.eventBus.color] || "#64748B" },
    { label: "CPU", value: data.cpu.value, color: COLOR_MAP[data.cpu.color] || "#64748B" },
    { label: "Memory", value: data.memory.value, color: COLOR_MAP[data.memory.color] || "#64748B" },
    { label: "Uptime", value: data.uptime.value, color: COLOR_MAP[data.uptime.color] || "#64748B" },
    { label: "Errors", value: String(data.errorCount), color: data.errorCount > 0 ? "#EF4444" : "#22C55E" },
  ];

  if (loading) {
    return (
      <div style={{ display: "grid", gridTemplateColumns: "repeat(10, 1fr)", gap: 6, padding: "8px 0" }}>
        {items.map((item) => (
          <div key={item.label} style={{ background: "#11151C", border: "1px solid #262F3D", borderRadius: 8, padding: "8px 10px" }}>
            <div style={{ color: "#64748B", fontSize: 8, fontWeight: 900, textTransform: "uppercase" }}>{item.label}</div>
            <div style={{ color: "#64748B", fontSize: 12, fontWeight: 900 }}>--</div>
          </div>
        ))}
      </div>
    );
  }

  return (
    <div style={{ display: "grid", gridTemplateColumns: "repeat(10, 1fr)", gap: 6, padding: "8px 0" }}>
      {items.map((item) => (
        <div key={item.label} style={{ background: "#11151C", border: "1px solid #262F3D", borderRadius: 8, padding: "8px 10px", display: "flex", flexDirection: "column", gap: 2 }}>
          <div style={{ display: "flex", alignItems: "center", gap: 4 }}>
            <span style={{ width: 6, height: 6, borderRadius: "50%", background: item.color, flexShrink: 0 }} />
            <div style={{ color: "#64748B", fontSize: 8, fontWeight: 900, textTransform: "uppercase", letterSpacing: "0.08em" }}>{item.label}</div>
          </div>
          <div style={{ color: item.color, fontSize: 13, fontWeight: 900, lineHeight: 1.1, fontFamily: "'JetBrains Mono', monospace" }}>
            {"score" in item ? `${item.value} (${item.score}%)` : item.value}
          </div>
        </div>
      ))}
    </div>
  );
});

export default _PlatformHealthStrip;
