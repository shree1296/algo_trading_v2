import { useShell } from "../context/ShellContext";
import { useBrokerStatus } from "../../../dashboard_v2/Hooks/useBrokerStatus";
import { Wifi, WifiOff, Clock } from "lucide-react";

export function StatusBar() {
  const { statusBarVisible } = useShell();
  const broker = useBrokerStatus(10000);

  if (!statusBarVisible) return null;

  const now = new Date();
  const timeStr = now.toLocaleTimeString("en-IN", { hour12: false });

  return (
    <footer
      style={{
        height: 24,
        flexShrink: 0,
        display: "flex",
        alignItems: "center",
        justifyContent: "space-between",
        padding: "0 12px",
        borderTop: "1px solid #1E293B",
        background: "#0B1220",
        fontSize: 10,
        color: "#64748B",
        fontFamily: "'JetBrains Mono', monospace",
        gap: 16,
      }}
    >
      {/* Left: Broker + Connection status */}
      <div style={{ display: "flex", alignItems: "center", gap: 12 }}>
        <div style={{ display: "flex", alignItems: "center", gap: 4 }}>
          {broker.isConnected ? (
            <Wifi size={10} style={{ color: "#22C55E" }} />
          ) : (
            <WifiOff size={10} style={{ color: "#EF4444" }} />
          )}
          <span
            style={{
              fontWeight: 700,
              color: broker.isConnected ? "#22C55E" : "#EF4444",
            }}
          >
            {broker.isConnected ? "LIVE" : "DISCONNECTED"}
          </span>
        </div>

        <span style={{ color: "#475569" }}>|</span>

        <span>
          Latency:{" "}
          <span style={{ fontWeight: 700, color: "#94A3B8" }}>
            {broker.status?.performance?.last_api_latency_ms ?? "--"} ms
          </span>
        </span>

        <span style={{ color: "#475569" }}>|</span>

        <span>
          Session:{" "}
          <span
            style={{
              fontWeight: 700,
              color: broker.sessionValid ? "#22C55E" : "#F59E0B",
            }}
          >
            {broker.sessionValid ? "Valid" : "Auth Required"}
          </span>
        </span>
      </div>

      {/* Right: Time + Version */}
      <div style={{ display: "flex", alignItems: "center", gap: 12 }}>
        <span style={{ display: "flex", alignItems: "center", gap: 4 }}>
          <Clock size={10} />
          {timeStr}
        </span>
        <span style={{ color: "#475569" }}>|</span>
        <span style={{ fontWeight: 700, color: "#475569" }}>v2.0</span>
      </div>
    </footer>
  );
}

