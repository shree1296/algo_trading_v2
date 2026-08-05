import type { NavigationModule, NavigationGroup } from "./types";
import { NavigationItem } from "./NavigationItem";

interface NavigationSectionProps {
  group: NavigationGroup;
  modules: NavigationModule[];
  collapsed: boolean;
}

export function NavigationSection({ group, modules, collapsed }: NavigationSectionProps) {
  if (modules.length === 0) return null;

  return (
    <div style={{ marginBottom: collapsed ? 4 : 16 }}>
      {!collapsed && (
        <div
          style={{
            padding: "0 12px",
            marginBottom: 6,
            marginTop: 4,
          }}
        >
          <span
            style={{
              fontSize: 9,
              fontWeight: 900,
              textTransform: "uppercase",
              letterSpacing: "0.12em",
              color: "#475569",
            }}
          >
            {group}
          </span>
        </div>
      )}
      <div style={{ display: "flex", flexDirection: "column", gap: 1 }}>
        {modules.map((mod) => (
          <NavigationItem key={mod.id} module={mod} collapsed={collapsed} />
        ))}
      </div>
    </div>
  );
}

