/**
 * ===============================================================
 * GlobalHeader — Config-driven app header
 * Layer: AppShell
 * ===============================================================
 *
 * All metric labels, data sources, and formatting are defined in
 * `./metrics.ts`. To add/remove/reorder metrics, edit that file.
 * The JSX below is purely structural — no hardcoded metric labels.
 *
 * Architecture:
 *
 *   GlobalHeader
 *   +-- Left:   Portfolio metrics (capital, P&L, margin)
 *   +-- Center: Live market indices (NIFTY, BANKNIFTY, etc.)
 *   +-- Right:  System state + action buttons
 *
 * Each metric renders through:
 *   useHeaderMetrics resolves value from correct data source
 *   deriveMetricColor status-aware Tailwind class
 *   renderMetricValue formatter from metric config
 *
 * Data sources are independent:
 *   - portfolio data: useDashboard (HTTP poll)
 *   - broker status: useBrokerStatus (HTTP poll)
 *   - index ticks: useMarketStreamTick (WebSocket via MarketStreamProvider)
 *   - connection state: useMarketStreamConnection (derived from WS health)
 *
 * ===============================================================
 */

import { useShell } from "../context/ShellContext";
import {
  useHeaderMetrics,
  deriveMetricColor,
  renderMetricValue,
  type DataSourceState,
} from "./useHeaderMetrics";
import { HEADER_METRICS, type HeaderMetricDef } from "./metrics";
import { Menu, Bug, Command, Sun, Moon } from "lucide-react";

// Metric label/value pair

function HeaderLabel({
  label,
  value,
  colorClass,
}: {
  label: string;
  value: string;
  colorClass: string;
}) {
  return (
    <div
      style={{
        display: "flex",
        flexDirection: "column",
        gap: 0,
        lineHeight: 1.2,
      }}
    >
      <span
        style={{
          fontSize: 8,
          fontWeight: 900,
          textTransform: "uppercase",
          letterSpacing: "0.08em",
          color: "#64748B",
        }}
      >
        {label}
      </span>
      <span
        style={{
          fontSize: 13,
          fontWeight: 700,
          fontFamily: "'JetBrains Mono', monospace",
        }}
        className={colorClass}
      >
        {value}
      </span>
    </div>
  );
}

// Group of metrics rendered from config array

function MetricsGroup({
  metrics,
  values,
  sources,
}: {
  metrics: HeaderMetricDef[];
  values: Record<string, string | number | null>;
  sources: Record<string, DataSourceState>;
}) {
  return (
    <>
      {metrics.map((def) => {
        const rawValue = values[def.id] ?? null;
        const source = sources[def.dataSource];
        const colorClass = deriveMetricColor(def, rawValue, source);
        const display = renderMetricValue(rawValue, def);
        return (
          <HeaderLabel
            key={def.id}
            label={def.label}
            value={display}
            colorClass={colorClass}
          />
        );
      })}
    </>
  );
}

// Main header component

export function GlobalHeader() {
  const {
    sidebarCollapsed,
    toggleSidebar,
    developerConsoleOpen,
    toggleDeveloperConsole,
    toggleCommandPalette,
    theme,
    toggleTheme,
  } = useShell();

  const { values, sources } = useHeaderMetrics();

  const leftMetrics = HEADER_METRICS.filter((m) => m.section === "left");
  const centerMetrics = HEADER_METRICS.filter((m) => m.section === "center");
  const rightMetrics = HEADER_METRICS.filter((m) => m.section === "right");

  return (
    <header
      style={{
        height: 48,
        flexShrink: 0,
        display: "flex",
        alignItems: "center",
        justifyContent: "space-between",
        padding: "0 12px 0 8px",
        borderBottom: "1px solid #1E293B",
        background: "#050A14",
        gap: 8,
      }}
    >
      {/* LEFT: Sidebar toggle + portfolio metrics */}
      <div style={{ display: "flex", alignItems: "center", gap: 16 }}>
        <button
          onClick={toggleSidebar}
          style={{
            background: "none",
            border: "none",
            color: "#64748B",
            cursor: "pointer",
            display: "flex",
            alignItems: "center",
            padding: 4,
            borderRadius: 4,
          }}
          title={sidebarCollapsed ? "Expand sidebar" : "Collapse sidebar"}
        >
          <Menu size={16} />
        </button>

        <div style={{ display: "flex", alignItems: "center", gap: 20 }}>
          <MetricsGroup
            metrics={leftMetrics}
            values={values}
            sources={sources}
          />
        </div>
      </div>

      {/* CENTER: Live market indices */}
      <div style={{ display: "flex", alignItems: "center", gap: 20 }}>
        <MetricsGroup
          metrics={centerMetrics}
          values={values}
          sources={sources}
        />
      </div>

      {/* RIGHT: System state + action buttons */}
      <div style={{ display: "flex", alignItems: "center", gap: 12 }}>
        <div style={{ display: "flex", alignItems: "center", gap: 16 }}>
          <MetricsGroup
            metrics={rightMetrics}
            values={values}
            sources={sources}
          />
        </div>

        <div style={{ display: "flex", alignItems: "center", gap: 4 }}>
          <button
            onClick={toggleCommandPalette}
            style={{
              background: "none",
              border: "1px solid #1E293B",
              color: "#64748B",
              cursor: "pointer",
              display: "flex",
              alignItems: "center",
              gap: 4,
              padding: "4px 8px",
              borderRadius: 4,
              fontSize: 10,
              fontWeight: 700,
            }}
            title="Command palette (Ctrl+K)"
          >
            <Command size={12} />
            <span>Commands</span>
          </button>

          <button
            onClick={toggleTheme}
            style={{
              background: "none",
              border: "1px solid #1E293B",
              color: "#64748B",
              cursor: "pointer",
              display: "flex",
              alignItems: "center",
              padding: "4px 6px",
              borderRadius: 4,
            }}
            title={"Switch to " + (theme === "dark" ? "light" : "dark") + " theme"}
          >
            {theme === "dark" ? <Sun size={14} /> : <Moon size={14} />}
          </button>

          <button
            onClick={toggleDeveloperConsole}
            style={{
              background: developerConsoleOpen
                ? "rgba(59, 130, 246, 0.15)"
                : "none",
              border: developerConsoleOpen
                ? "1px solid rgba(59, 130, 246, 0.3)"
                : "1px solid #1E293B",
              color: developerConsoleOpen ? "#60A5FA" : "#64748B",
              cursor: "pointer",
              display: "flex",
              alignItems: "center",
              padding: "4px 6px",
              borderRadius: 4,
            }}
            title="Developer console (Ctrl+Shift+D)"
          >
            <Bug size={14} />
          </button>
        </div>
      </div>
    </header>
  );
}
