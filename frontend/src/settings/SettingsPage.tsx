import { useState } from "react";
import { useShell } from "../layouts/AppShell/context/ShellContext";
import {
  Sun,
  Moon,
  Monitor,
  Wifi,
  Shield,
  Bell,
  BarChart3,
  Bug,
  Keyboard,
  Info,
  ChevronRight,
} from "lucide-react";

// ── Section component ─────────────────────────────────────────────

function Section({
  icon,
  title,
  description,
  children,
  defaultOpen = false,
}: {
  icon: React.ReactNode;
  title: string;
  description?: string;
  children: React.ReactNode;
  defaultOpen?: boolean;
}) {
  const [open, setOpen] = useState(defaultOpen);

  return (
    <div
      style={{
        background: "#0B1220",
        border: "1px solid #1E293B",
        borderRadius: 10,
        overflow: "hidden",
      }}
    >
      <button
        onClick={() => setOpen(!open)}
        style={{
          width: "100%",
          display: "flex",
          alignItems: "center",
          gap: 10,
          padding: "12px 16px",
          background: "none",
          border: "none",
          color: "#F8FAFC",
          cursor: "pointer",
          textAlign: "left",
          fontSize: 13,
          fontWeight: 700,
        }}
      >
        <span style={{ color: "#3B82F6", display: "flex" }}>{icon}</span>
        <div style={{ flex: 1 }}>
          <span>{title}</span>
          {description && (
            <div style={{ fontSize: 10, color: "#64748B", fontWeight: 600, marginTop: 1 }}>{description}</div>
          )}
        </div>
        <ChevronRight
          size={14}
          style={{
            color: "#475569",
            transition: "transform 0.2s",
            transform: open ? "rotate(90deg)" : "rotate(0deg)",
          }}
        />
      </button>
      {open && <div style={{ padding: "0 16px 16px" }}>{children}</div>}
    </div>
  );
}

// ── Toggle row ─────────────────────────────────────────────────────

function ToggleRow({
  label,
  description,
  checked,
  onChange,
}: {
  label: string;
  description?: string;
  checked: boolean;
  onChange: (v: boolean) => void;
}) {
  return (
    <div
      style={{
        display: "flex",
        alignItems: "center",
        justifyContent: "space-between",
        padding: "8px 0",
        borderBottom: "1px solid rgba(30, 41, 59, 0.5)",
      }}
    >
      <div>
        <div style={{ fontSize: 12, fontWeight: 600, color: "#F8FAFC" }}>{label}</div>
        {description && <div style={{ fontSize: 10, color: "#64748B" }}>{description}</div>}
      </div>
      <button
        onClick={() => onChange(!checked)}
        style={{
          width: 36,
          height: 20,
          borderRadius: 10,
          border: "none",
          cursor: "pointer",
          background: checked ? "#3B82F6" : "#1E293B",
          position: "relative",
          transition: "background 0.2s",
        }}
      >
        <div
          style={{
            width: 16,
            height: 16,
            borderRadius: "50%",
            background: "#fff",
            position: "absolute",
            top: 2,
            left: checked ? 18 : 2,
            transition: "left 0.2s",
          }}
        />
      </button>
    </div>
  );
}

// ── Settings Page ──────────────────────────────────────────────────

export default function SettingsPage() {
  const { theme, setTheme, statusBarVisible, toggleStatusBar, toggleDeveloperConsole } = useShell();

  return (
    <div
      style={{
        height: "100%",
        width: "100%",
        background: "#050A14",
        color: "#F8FAFC",
        display: "flex",
        flexDirection: "column",
        overflow: "hidden",
      }}
    >
      <div style={{ flex: 1, overflow: "auto", padding: "16px 20px" }}>
        {/* Page title */}
        <div style={{ marginBottom: 20 }}>
          <h1
            style={{
              fontSize: 18,
              fontWeight: 900,
              color: "#F8FAFC",
              margin: 0,
              letterSpacing: "0.02em",
            }}
          >
            Settings
          </h1>
          <p style={{ fontSize: 11, color: "#64748B", marginTop: 4, fontWeight: 600 }}>
            Configure your trading terminal
          </p>
        </div>

        {/* Settings sections */}
        <div style={{ display: "flex", flexDirection: "column", gap: 8, maxWidth: 600 }}>
          {/* ═══ General ════════════════════════════════════════ */}
          <Section icon={<Monitor size={16} />} title="General" description="Appearance, layout, and display preferences">
            <div style={{ display: "flex", gap: 6, marginBottom: 12 }}>
              {[
                { mode: "dark" as const, label: "Dark", icon: <Moon size={14} /> },
                { mode: "light" as const, label: "Light", icon: <Sun size={14} /> },
              ].map((opt) => (
                <button
                  key={opt.mode}
                  onClick={() => setTheme(opt.mode)}
                  style={{
                    flex: 1,
                    display: "flex",
                    alignItems: "center",
                    justifyContent: "center",
                    gap: 6,
                    padding: "8px 12px",
                    borderRadius: 8,
                    border: theme === opt.mode ? "1px solid #3B82F6" : "1px solid #1E293B",
                    background: theme === opt.mode ? "rgba(59,130,246,0.1)" : "transparent",
                    color: theme === opt.mode ? "#60A5FA" : "#94A3B8",
                    cursor: "pointer",
                    fontSize: 11,
                    fontWeight: 700,
                  }}
                >
                  {opt.icon}
                  {opt.label}
                </button>
              ))}
            </div>
            <ToggleRow label="Status Bar" description="Show status bar at bottom" checked={statusBarVisible} onChange={toggleStatusBar} />
          </Section>

          {/* ═══ Theme ══════════════════════════════════════════ */}
          <Section icon={<PaletteIcon />} title="Theme" description="Advanced theme customization">
            <div style={{ fontSize: 11, color: "#64748B", padding: "8px 0" }}>
              Custom theme settings coming soon. Dark and Light modes are available in General.
            </div>
          </Section>

          {/* ═══ Broker ═════════════════════════════════════════ */}
          <Section icon={<Wifi size={16} />} title="Broker Connection" description="Zerodha Kite connectivity">
            <div style={{ fontSize: 11, color: "#64748B", padding: "8px 0" }}>
              Broker settings are managed through the backend. Use the Developer Console to verify connection status.
            </div>
          </Section>

          {/* ═══ Notifications ══════════════════════════════════ */}
          <Section icon={<Bell size={16} />} title="Notifications" description="Alerts and system notifications">
            <ToggleRow label="Trade Alerts" description="Notify on new trade signals" checked={true} onChange={() => {}} />
            <ToggleRow label="Risk Warnings" description="Alert on margin/risk threshold breaches" checked={true} onChange={() => {}} />
            <ToggleRow label="System Updates" description="Notify on backend status changes" checked={false} onChange={() => {}} />
          </Section>

          {/* ═══ Performance ════════════════════════════════════ */}
          <Section icon={<BarChart3 size={16} />} title="Performance" description="Data refresh and caching">
            <div style={{ fontSize: 11, color: "#64748B", padding: "8px 0" }}>
              <span style={{ fontWeight: 700, color: "#94A3B8" }}>Dashboard Refresh:</span> Every 1s<br />
              <span style={{ fontWeight: 700, color: "#94A3B8" }}>Market Data:</span> Real-time via WebSocket<br />
              <span style={{ fontWeight: 700, color: "#94A3B8" }}>Option Chain:</span> Polled every 2.5s
            </div>
          </Section>

          {/* ═══ Developer ══════════════════════════════════════ */}
          <Section icon={<Bug size={16} />} title="Developer" description="Diagnostics and debugging tools">
            <ToggleRow
              label="Developer Console"
              description="Inspect API endpoints and service status (Ctrl+Shift+D)"
              checked={false}
              onChange={toggleDeveloperConsole}
            />
            <div style={{ fontSize: 10, color: "#64748B", padding: "4px 0" }}>
              Keyboard shortcut: <kbd style={{ fontFamily: "'JetBrains Mono', monospace", background: "#1E293B", padding: "1px 5px", borderRadius: 3, color: "#94A3B8" }}>Ctrl+Shift+D</kbd>
            </div>
          </Section>

          {/* ═══ Keyboard Shortcuts ═════════════════════════════ */}
          <Section
            icon={<Keyboard size={16} />}
            title="Keyboard Shortcuts"
            description="Available command shortcuts"
            defaultOpen
          >
            {[
              { keys: "Ctrl+Shift+D", action: "Toggle Developer Console" },
              { keys: "Ctrl+K", action: "Command Palette" },
              { keys: "Esc", action: "Close all overlays" },
              { keys: "G T", action: "Go to Trading Cockpit" },
              { keys: "G M", action: "Go to Market Intelligence" },
              { keys: "G O", action: "Go to Opportunities" },
              { keys: "G P", action: "Go to Portfolio" },
              { keys: "G L", action: "Go to AI Learning" },
              { keys: "G B", action: "Go to Backtesting" },
              { keys: "G S", action: "Go to Monitoring" },
            ].map((shortcut) => (
              <div
                key={shortcut.keys}
                style={{
                  display: "flex",
                  justifyContent: "space-between",
                  padding: "4px 0",
                  borderBottom: "1px solid rgba(30, 41, 59, 0.3)",
                  fontSize: 11,
                }}
              >
                <span style={{ color: "#94A3B8" }}>{shortcut.action}</span>
                <kbd
                  style={{
                    fontFamily: "'JetBrains Mono', monospace",
                    background: "#1E293B",
                    padding: "1px 6px",
                    borderRadius: 3,
                    color: "#F8FAFC",
                    fontSize: 10,
                  }}
                >
                  {shortcut.keys}
                </kbd>
              </div>
            ))}
          </Section>

          {/* ═══ About ══════════════════════════════════════════ */}
          <Section icon={<Info size={16} />} title="About" description="Version and system information">
            <div style={{ fontSize: 11, color: "#64748B", padding: "8px 0", lineHeight: 1.6 }}>
              <div><span style={{ fontWeight: 700, color: "#94A3B8" }}>Application:</span> Algo Trading Terminal</div>
              <div><span style={{ fontWeight: 700, color: "#94A3B8" }}>Version:</span> 2.0.0</div>
              <div><span style={{ fontWeight: 700, color: "#94A3B8" }}>Backend:</span> FastAPI + Python</div>
              <div><span style={{ fontWeight: 700, color: "#94A3B8" }}>Frontend:</span> React 19 + TypeScript</div>
              <div><span style={{ fontWeight: 700, color: "#94A3B8" }}>Data Feed:</span> Zerodha Kite</div>
            </div>
          </Section>
        </div>
      </div>
    </div>
  );
}

// ── Palette icon (lucide doesn't have one, so inline SVG) ─────────

function PaletteIcon() {
  return (
    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="#3B82F6" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <circle cx="12" cy="12" r="10" />
      <path d="M12 2a7 7 0 0 1 7 7c0 2.5-2 4.5-4.5 4.5h-1.8a1.5 1.5 0 0 0-1.5 1.5c0 .8.3 1.5.8 2.1a5 5 0 0 1 .2 5.4" />
      <circle cx="8" cy="8" r="1" fill="#3B82F6" />
      <circle cx="16" cy="8" r="1" fill="#3B82F6" />
    </svg>
  );
}

