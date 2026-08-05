import { useEffect, useState, useCallback } from "react";
import { useShell } from "../context/ShellContext";
import { X, RefreshCw } from "lucide-react";
import api from "../../../services/api";

// ── Types ──────────────────────────────────────────────────────────

interface ServiceStatus {
  name: string;
  status: string;
  lastCheck: string;
  latency?: number;
  error?: string;
}

const SERVICES = [
  { name: "Dashboard API", endpoint: "/api/v1/dashboard/header" },
  { name: "Market API", endpoint: "/api/v1/market/nifty-option-chain" },
  { name: "Portfolio API", endpoint: "/api/v2/portfolio" },
  { name: "Learning API", endpoint: "/api/v2/learning/summary" },
  { name: "Opportunity API", endpoint: "/api/v1/scanner/current-decision" },
  { name: "Broker Status", endpoint: "/api/v1/broker/connection-status" },
  { name: "System Health", endpoint: "/api/v1/system/health" },
  { name: "Monitoring", endpoint: "/api/v1/monitoring/health" },
];

// ── Styles ─────────────────────────────────────────────────────────

const styles = {
  overlay: {
    position: "fixed" as const,
    top: 0,
    right: 0,
    width: 420,
    height: "100vh",
    background: "#0B1220",
    borderLeft: "1px solid #1E293B",
    zIndex: 1000,
    display: "flex",
    flexDirection: "column" as const,
    boxShadow: "-4px 0 20px rgba(0,0,0,0.4)",
  },
  header: {
    display: "flex",
    alignItems: "center",
    justifyContent: "space-between",
    padding: "12px 16px",
    borderBottom: "1px solid #1E293B",
  },
  title: {
    fontSize: 12,
    fontWeight: 900,
    textTransform: "uppercase" as const,
    letterSpacing: "0.08em",
    color: "#F8FAFC",
    display: "flex",
    alignItems: "center",
    gap: 8,
  },
  badge: {
    fontSize: 8,
    fontWeight: 700,
    color: "#64748B",
    background: "#1E293B",
    padding: "1px 6px",
    borderRadius: 4,
  },
  content: {
    flex: 1,
    overflow: "auto",
    padding: 12,
  },
  serviceRow: {
    display: "flex",
    alignItems: "center",
    justifyContent: "space-between",
    padding: "8px 12px",
    borderBottom: "1px solid rgba(30, 41, 59, 0.5)",
    fontSize: 11,
  },
  statusDot: (status: string) => ({
    width: 6,
    height: 6,
    borderRadius: "50%",
    background:
      status === "healthy" || status === "connected"
        ? "#22C55E"
        : status === "error" || status === "disconnected"
          ? "#EF4444"
          : "#F59E0B",
    flexShrink: 0,
  }),
};

// ── Component ──────────────────────────────────────────────────────

export function DeveloperConsole() {
  const { developerConsoleOpen, setDeveloperConsoleOpen } = useShell();
  const [services, setServices] = useState<ServiceStatus[]>([]);
  const [refreshing, setRefreshing] = useState(false);

  const checkServices = useCallback(async () => {
    setRefreshing(true);
    const results: ServiceStatus[] = [];

    for (const svc of SERVICES) {
      const start = performance.now();
      try {
        const resp = await api.get(svc.endpoint, { timeout: 5000 });
        const latency = Math.round(performance.now() - start);
        results.push({
          name: svc.name,
          status: resp.status >= 200 && resp.status < 300 ? "healthy" : "error",
          lastCheck: new Date().toLocaleTimeString("en-IN", { hour12: false }),
          latency,
        });
      } catch (err: unknown) {
        const latency = Math.round(performance.now() - start);
        results.push({
          name: svc.name,
          status: "error",
          lastCheck: new Date().toLocaleTimeString("en-IN", { hour12: false }),
          latency,
          error: err instanceof Error ? err.message : String(err),
        });
      }
    }

    setServices(results);
    setRefreshing(false);
  }, []);

  useEffect(() => {
    if (developerConsoleOpen) {
      checkServices();
    }
  }, [developerConsoleOpen, checkServices]);

  if (!developerConsoleOpen) return null;

  return (
    <div style={styles.overlay}>
      {/* Header */}
      <div style={styles.header}>
        <div style={styles.title}>
          <span>Developer Console</span>
          <span style={styles.badge}>{services.filter((s) => s.status === "healthy").length}/{SERVICES.length}</span>
        </div>
        <div style={{ display: "flex", gap: 4 }}>
          <button
            onClick={checkServices}
            disabled={refreshing}
            style={{
              background: "none",
              border: "1px solid #1E293B",
              color: "#64748B",
              cursor: "pointer",
              padding: "3px 6px",
              borderRadius: 4,
              display: "flex",
              alignItems: "center",
            }}
            title="Refresh"
          >
            <RefreshCw size={12} style={{ animation: refreshing ? "spin 1s linear infinite" : "none" }} />
          </button>
          <button
            onClick={() => setDeveloperConsoleOpen(false)}
            style={{
              background: "none",
              border: "1px solid #1E293B",
              color: "#64748B",
              cursor: "pointer",
              padding: "3px 6px",
              borderRadius: 4,
              display: "flex",
              alignItems: "center",
            }}
            title="Close (Esc)"
          >
            <X size={12} />
          </button>
        </div>
      </div>

      {/* Service status list */}
      <div style={styles.content}>
        <div style={{ fontSize: 9, fontWeight: 900, textTransform: "uppercase", letterSpacing: "0.08em", color: "#475569", marginBottom: 8 }}>
          API Endpoints
        </div>
        {services.map((svc) => (
          <div key={svc.name} style={styles.serviceRow}>
            <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
              <div style={styles.statusDot(svc.status)} />
              <span style={{ fontWeight: 700, color: "#F8FAFC" }}>{svc.name}</span>
            </div>
            <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
              <span style={{ color: "#64748B", fontSize: 10 }}>
                {svc.latency != null ? `${svc.latency}ms` : "--"}
              </span>
              <span
                style={{
                  fontSize: 8,
                  fontWeight: 700,
                  textTransform: "uppercase",
                  color: svc.status === "healthy" ? "#22C55E" : "#EF4444",
                }}
              >
                {svc.status}
              </span>
            </div>
          </div>
        ))}

        {services.some((s) => s.error) && (
          <>
            <div style={{ fontSize: 9, fontWeight: 900, textTransform: "uppercase", letterSpacing: "0.08em", color: "#EF4444", marginTop: 16, marginBottom: 8 }}>
              Errors
            </div>
            {services
              .filter((s) => s.error)
              .map((svc) => (
                <div key={svc.name} style={{ padding: "4px 12px", fontSize: 9, color: "#EF4444", fontFamily: "'JetBrains Mono', monospace" }}>
                  <strong>{svc.name}:</strong> {svc.error}
                </div>
              ))}
          </>
        )}

        {/* Help section */}
        <div style={{ marginTop: 24, padding: "12px", background: "#050A14", borderRadius: 8, border: "1px solid #1E293B" }}>
          <div style={{ fontSize: 9, fontWeight: 900, textTransform: "uppercase", letterSpacing: "0.08em", color: "#475569", marginBottom: 8 }}>
            Keyboard Shortcuts
          </div>
          {[
            { key: "Ctrl+Shift+D", action: "Toggle Developer Console" },
            { key: "Ctrl+K", action: "Command Palette" },
            { key: "Esc", action: "Close drawers" },
          ].map((shortcut) => (
            <div key={shortcut.key} style={{ display: "flex", justifyContent: "space-between", padding: "2px 0", fontSize: 10 }}>
              <span style={{ fontFamily: "'JetBrains Mono', monospace", color: "#94A3B8" }}>{shortcut.key}</span>
              <span style={{ color: "#64748B" }}>{shortcut.action}</span>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}

