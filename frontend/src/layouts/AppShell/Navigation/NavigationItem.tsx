import { NavLink } from "react-router-dom";
import type { NavigationModule } from "./types";

interface NavigationItemProps {
  module: NavigationModule;
  collapsed: boolean;
}

export function NavigationItem({ module, collapsed }: NavigationItemProps) {
  if (module.disabled) {
    return (
      <div
        className="nav-item disabled"
        title={module.label}
        style={{
          display: "flex",
          alignItems: "center",
          gap: 10,
          padding: collapsed ? "10px 0" : "8px 12px",
          borderRadius: 8,
          color: "#475569",
          cursor: "not-allowed",
          fontSize: 13,
          fontWeight: 600,
          justifyContent: collapsed ? "center" : "flex-start",
          opacity: 0.4,
        }}
      >
        <span style={{ flexShrink: 0, display: "flex", alignItems: "center" }}>
          {module.icon}
        </span>
        {!collapsed && <span>{module.label}</span>}
        {!collapsed && module.shortcut && (
          <span
            style={{
              marginLeft: "auto",
              fontSize: 9,
              color: "#475569",
              fontFamily: "'JetBrains Mono', monospace",
              background: "#1E293B",
              padding: "1px 5px",
              borderRadius: 3,
            }}
          >
            {module.shortcut}
          </span>
        )}
      </div>
    );
  }

  return (
    <NavLink
      to={module.path}
      end={module.isHome}
      title={module.label}
      style={({ isActive }) => ({
        display: "flex",
        alignItems: "center",
        gap: 10,
        padding: collapsed ? "10px 0" : "8px 12px",
        borderRadius: 8,
        color: isActive ? "#60A5FA" : "#94A3B8",
        background: isActive ? "rgba(59, 130, 246, 0.1)" : "transparent",
        border: isActive ? "1px solid rgba(59, 130, 246, 0.3)" : "1px solid transparent",
        textDecoration: "none",
        fontSize: 13,
        fontWeight: isActive ? 700 : 600,
        cursor: "pointer",
        transition: "all 0.15s ease",
        justifyContent: collapsed ? "center" : "flex-start",
        position: "relative",
      })}
      onMouseEnter={(e) => {
        if (!e.currentTarget.classList.contains("active")) {
          e.currentTarget.style.background = "rgba(255,255,255,0.03)";
        }
      }}
      onMouseLeave={(e) => {
        if (!e.currentTarget.classList.contains("active")) {
          e.currentTarget.style.background = "transparent";
        }
      }}
    >
      <span style={{ flexShrink: 0, display: "flex", alignItems: "center" }}>
        {module.icon}
      </span>
      {!collapsed && <span>{module.label}</span>}
      {!collapsed && module.badge && (
        <span
          style={{
            marginLeft: "auto",
            background: "#3B82F6",
            color: "#fff",
            fontSize: 9,
            fontWeight: 900,
            padding: "0px 6px",
            borderRadius: 10,
            minWidth: 18,
            textAlign: "center",
            lineHeight: "16px",
          }}
        >
          {module.badge}
        </span>
      )}
      {!collapsed && module.shortcut && (
        <span
          style={{
            marginLeft: collapsed ? 0 : "auto",
            fontSize: 9,
            color: "#475569",
            fontFamily: "'JetBrains Mono', monospace",
            background: "#1E293B",
            padding: "1px 5px",
            borderRadius: 3,
          }}
        >
          {module.shortcut}
        </span>
      )}
    </NavLink>
  );
}

