import { useCallback, useMemo, useState } from "react";
import { useNavigate } from "react-router-dom";
import { MonitoringProvider } from "./providers/MonitoringProvider";
import PlatformHealthStrip from "./components/KPIBar/PlatformHealthStrip";
import RuntimeHealthPanel from "./components/RuntimeHealth/RuntimeHealthPanel";
import WebSocketStatusPanel from "./components/WebSocketStatus/WebSocketStatusPanel";
import EventBusPanel from "./components/EventBus/EventBusPanel";
import SchedulerPanel from "./components/Scheduler/SchedulerPanel";
import BrokerConnectivityPanel from "./components/BrokerConnectivity/BrokerConnectivityPanel";
import SystemMetricsPanel from "./components/SystemMetrics/SystemMetricsPanel";
import LogViewerPanel from "./components/LogViewer/LogViewerPanel";
import DebugEndpointsPanel from "./components/DebugEndpoints/DebugEndpointsPanel";
import LatencyDashboardPanel from "./components/LatencyDashboard/LatencyDashboardPanel";
import AlertsPanel from "./components/Alerts/AlertsPanel";

const LAYOUT = {
  header: { height: 48 },
  kpi: { height: 72 },
};

type ViewMode = "grid" | "runtime" | "websocket" | "broker" | "eventbus" | "scheduler" | "metrics" | "latency" | "alerts" | "logs" | "debug";

const VIEWS = [
  { key: "grid", label: "Grid View" },
  { key: "runtime", label: "Runtime" },
  { key: "websocket", label: "WebSocket" },
  { key: "broker", label: "Broker" },
  { key: "eventbus", label: "Event Bus" },
  { key: "scheduler", label: "Scheduler" },
  { key: "metrics", label: "Metrics" },
  { key: "latency", label: "Latency" },
  { key: "alerts", label: "Alerts" },
  { key: "logs", label: "Logs" },
  { key: "debug", label: "Debug" },
];

function MonitoringInner() {
  const navigate = useNavigate();
  const [viewMode, setViewMode] = useState<ViewMode>("grid");

  const handleNavigation = useCallback(
    (path: string) => (e: React.MouseEvent) => {
      e.preventDefault();
      navigate(path);
    },
    [navigate]
  );

  const navButtons = useMemo(
    () => [
      { label: "Trading Cockpit", path: "/" },
      { label: "Market Intelligence", path: "/market-intelligence" },
      { label: "Opportunity Center", path: "/opportunities" },
    ],
    []
  );

  const viewTabs = useMemo(
    () => (
      <div style={{ display: "flex", gap: 3, flexWrap: "wrap" }}>
        {VIEWS.map((v) => (
          <button
            key={v.key}
            onClick={() => setViewMode(v.key as ViewMode)}
            style={{
              background: viewMode === v.key ? "#1E293B" : "transparent",
              border: viewMode === v.key ? "1px solid #3B82F6" : "1px solid #262F3D",
              color: viewMode === v.key ? "#60A5FA" : "#94A3B8",
              borderRadius: 4,
              padding: "2px 8px",
              cursor: "pointer",
              fontSize: 8,
              fontWeight: 700,
              textTransform: "uppercase",
              letterSpacing: "0.04em",
            }}
          >
            {v.label}
          </button>
        ))}
      </div>
    ),
    [viewMode]
  );

  return (
    <div
      style={{
        height: "100vh",
        width: "100%",
        background: "#050A14",
        color: "#F8FAFC",
        display: "flex",
        flexDirection: "column",
        overflow: "hidden",
      }}
    >
      {/* ── Header ──────────────────────────────────────────── */}
      <header
        style={{
          height: LAYOUT.header.height,
          flexShrink: 0,
          display: "flex",
          alignItems: "center",
          justifyContent: "space-between",
          padding: "0 16px",
          borderBottom: "1px solid #262F3D",
          background: "#0B1220",
        }}
      >
        <div style={{ display: "flex", alignItems: "center", gap: 16 }}>
          <div
            style={{
              fontSize: 14,
              fontWeight: 900,
              textTransform: "uppercase",
              letterSpacing: "0.08em",
              color: "#3B82F6",
            }}
          >
            System Monitoring
          </div>
          {viewTabs}
        </div>

        <div style={{ display: "flex", gap: 6 }}>
          {navButtons.map((btn) => (
            <button
              key={btn.path}
              onClick={handleNavigation(btn.path)}
              style={{
                background: "transparent",
                border: "1px solid #262F3D",
                color: "#94A3B8",
                borderRadius: 6,
                padding: "5px 10px",
                cursor: "pointer",
                fontSize: 9,
                fontWeight: 700,
                textTransform: "uppercase",
                letterSpacing: "0.04em",
              }}
            >
              {btn.label}
            </button>
          ))}
        </div>
      </header>

      {/* ── Content ─────────────────────────────────────────── */}
      <div
        style={{
          flex: 1,
          overflow: "auto",
          padding: "0 14px 16px",
        }}
      >
        {/* KPI Strip — always visible */}
        <PlatformHealthStrip />

        {viewMode === "grid" && (
          <>
            {/* Row 1: Runtime + WebSocket + Broker */}
            <div
              style={{
                display: "grid",
                gridTemplateColumns: "1fr 1fr 1fr",
                gap: 8,
                marginBottom: 8,
              }}
            >
              <RuntimeHealthPanel />
              <WebSocketStatusPanel />
              <BrokerConnectivityPanel />
            </div>

            {/* Row 2: Event Bus + Scheduler */}
            <div
              style={{
                display: "grid",
                gridTemplateColumns: "1fr 1fr",
                gap: 8,
                marginBottom: 8,
              }}
            >
              <EventBusPanel />
              <SchedulerPanel />
            </div>

            {/* Row 3: System Metrics + Latency */}
            <div
              style={{
                display: "grid",
                gridTemplateColumns: "1fr 1fr",
                gap: 8,
                marginBottom: 8,
              }}
            >
              <SystemMetricsPanel />
              <LatencyDashboardPanel />
            </div>

            {/* Row 4: Alerts */}
            <div style={{ marginBottom: 8 }}>
              <AlertsPanel />
            </div>

            {/* Row 5: Log Viewer */}
            <div style={{ marginBottom: 8 }}>
              <LogViewerPanel />
            </div>

            {/* Row 6: Debug Endpoints */}
            <div style={{ marginBottom: 8 }}>
              <DebugEndpointsPanel />
            </div>
          </>
        )}

        {/* Full-screen single view modes */}
        {viewMode === "runtime" && (
          <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr 1fr", gap: 8, marginBottom: 8 }}>
            <RuntimeHealthPanel />
          </div>
        )}
        {viewMode === "websocket" && <WebSocketStatusPanel />}
        {viewMode === "broker" && <BrokerConnectivityPanel />}
        {viewMode === "eventbus" && <EventBusPanel />}
        {viewMode === "scheduler" && <SchedulerPanel />}
        {viewMode === "metrics" && <SystemMetricsPanel />}
        {viewMode === "latency" && <LatencyDashboardPanel />}
        {viewMode === "alerts" && <AlertsPanel />}
        {viewMode === "logs" && <LogViewerPanel />}
        {viewMode === "debug" && <DebugEndpointsPanel />}
      </div>
    </div>
  );
}

export default function MonitoringPage() {
  return (
    <MonitoringProvider>
      <MonitoringInner />
    </MonitoringProvider>
  );
}
