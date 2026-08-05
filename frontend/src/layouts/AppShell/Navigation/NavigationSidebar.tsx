import { getModulesByGroup } from "./modules";
import { NavigationSection } from "./NavigationSection";
import styles from "./NavigationSidebar.module.css";
import { ShieldCheck } from "lucide-react";

const ORDERED_GROUPS = ["Trading", "Market", "AI", "System"] as const;

interface NavigationSidebarProps {
  /** When true, render icon-only (collapsed) navigation. Defaults to false (expanded). */
  collapsed?: boolean;
}

export function NavigationSidebar({ collapsed = false }: NavigationSidebarProps) {
  const grouped = getModulesByGroup();

  return (
    <aside
      className={`${styles.sidebar} ${collapsed ? styles.sidebarCollapsed : styles.sidebarExpanded}`}
    >
      {/* Logo / Brand */}
      <div className={styles.logo}>
        <span className={styles.logoIcon}>
          <ShieldCheck size={collapsed ? 20 : 18} />
        </span>
        {!collapsed && (
          <div style={{ display: "flex", flexDirection: "column", lineHeight: 1.3 }}>
            <span className={styles.logoText}>ALGO TRADING</span>
            <span className={styles.logoSubtitle}>Institutional Terminal</span>
          </div>
        )}
      </div>

      {/* Navigation */}
      <nav className={styles.nav}>
        {ORDERED_GROUPS.map((group) => (
          <NavigationSection
            key={group}
            group={group}
            modules={grouped[group]}
            collapsed={collapsed}
          />
        ))}
      </nav>
    </aside>
  );
}

