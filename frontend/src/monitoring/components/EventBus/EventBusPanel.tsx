import { memo } from "react";
import { useEventBus } from "../../hooks/useEventBus";

const _EventBusPanel = memo(function EventBusPanel() {
  const { data, loading } = useEventBus();

  if (loading && data.publishedEvents === 0) {
    return <Panel><div style={{ color: "#64748B", fontSize: 11, textAlign: "center", padding: 20 }}>Loading Event Bus...</div></Panel>;
  }

  return (
    <Panel>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 8 }}>
        <div style={{ color: "#F8FAFC", fontSize: 10, fontWeight: 900, textTransform: "uppercase", letterSpacing: "0.08em" }}>Event Bus</div>
        <div style={{ display: "flex", gap: 4, alignItems: "center" }}>
          <span style={{ width: 8, height: 8, borderRadius: "50%", background: data.queueHealthy ? "#22C55E" : "#EF4444" }} />
          <span style={{ color: data.queueHealthy ? "#22C55E" : "#EF4444", fontSize: 9, fontWeight: 900 }}>{data.queueHealthy ? "Healthy" : "Overloaded"}</span>
        </div>
      </div>

      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 4, marginBottom: 8 }}>
        <Metric label="Published" value={data.publishedEvents.toLocaleString()} color="#3B82F6" />
        <Metric label="Consumed" value={data.consumedEvents.toLocaleString()} color="#22C55E" />
        <Metric label="Queue Depth" value={String(data.queueDepth)} color={data.queueDepth > 500 ? "#EF4444" : data.queueDepth > 100 ? "#F59E0B" : "#22C55E"} />
        <Metric label="Dropped" value={String(data.droppedEvents)} color={data.droppedEvents > 0 ? "#EF4444" : "#22C55E"} />
        <Metric label="Avg Delay" value={data.averageDelayMs !== null ? `${data.averageDelayMs}ms` : "--"} color="#F59E0B" />
        <Metric label="Subscribers" value={String(data.subscriberCount)} color="#A855F7" />
        <Metric label="Slow Consumers" value={String(data.slowConsumers)} color={data.slowConsumers > 0 ? "#EF4444" : "#22C55E"} />
        <Metric label="Last Event" value={data.lastEvent ? data.lastEvent.slice(0, 20) : "--"} color="#64748B" />
      </div>

      {data.registeredEvents.length > 0 && (
        <div>
          <div style={{ color: "#64748B", fontSize: 8, fontWeight: 900, textTransform: "uppercase", marginBottom: 4 }}>Registered Events</div>
          <div style={{ maxHeight: 80, overflowY: "auto", display: "flex", flexWrap: "wrap", gap: 3 }}>
            {data.registeredEvents.map((evt) => (
              <span key={evt} style={{ background: "#3B82F61A", border: "1px solid #3B82F633", borderRadius: 4, padding: "2px 6px", color: "#60A5FA", fontSize: 8, fontWeight: 700 }}>{evt}</span>
            ))}
          </div>
        </div>
      )}
    </Panel>
  );
});

function Metric({ label, value, color }: { label: string; value: string; color: string }) {
  return (
    <div style={{ background: "#050A14", border: "1px solid #1E293B", borderRadius: 6, padding: "5px 8px" }}>
      <div style={{ color: "#64748B", fontSize: 7, fontWeight: 900, textTransform: "uppercase", letterSpacing: "0.06em" }}>{label}</div>
      <div style={{ color, fontSize: 11, fontWeight: 900, fontFamily: "'JetBrains Mono', monospace" }}>{value}</div>
    </div>
  );
}

function Panel({ children }: { children: React.ReactNode }) {
  return (
    <div style={{ background: "#11151C", border: "1px solid #262F3D", borderRadius: 10, padding: "10px 12px", height: "100%", display: "flex", flexDirection: "column" }}>
      {children}
    </div>
  );
}

export default _EventBusPanel;
