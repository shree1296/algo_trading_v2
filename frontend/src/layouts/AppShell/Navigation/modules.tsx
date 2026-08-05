import {
  LayoutDashboard,
  TrendingUp,
  BarChart3,
  Briefcase,
  BrainCircuit,
  BookOpen,
  Activity,
  Settings,
} from "lucide-react";
import type { NavigationModule, NavigationGroup } from "./types";

// ── Module registry ────────────────────────────────────────────────

export const NAVIGATION_MODULES: NavigationModule[] = [
  // ═══ Trading ══════════════════════════════════════════════════
  {
    id: "dashboard",
    label: "Dashboard",
    path: "/",
    icon: <LayoutDashboard size={18} />,
    group: "Trading" as NavigationGroup,
    isHome: true,
    shortcut: "G D",
  },
  {
    id: "cockpit",
    label: "Trading Cockpit",
    path: "/trading-cockpit",
    icon: <LayoutDashboard size={18} />,
    group: "Trading" as NavigationGroup,
    shortcut: "G T",
  },
  {
    id: "portfolio",
    label: "Portfolio",
    path: "/portfolio",
    icon: <Briefcase size={18} />,
    group: "Trading" as NavigationGroup,
    shortcut: "G P",
  },
  {
    id: "learning",
    label: "AI Learning",
    path: "/learning",
    icon: <BrainCircuit size={18} />,
    group: "AI" as NavigationGroup,
    shortcut: "G L",
  },

  // ═══ Market ══════════════════════════════════════════════════
  {
    id: "market",
    label: "Market Intelligence",
    path: "/market",
    icon: <TrendingUp size={18} />,
    group: "Market" as NavigationGroup,
    shortcut: "G M",
  },
  {
    id: "options",
    label: "Option Analytics",
    path: "/options",
    icon: <BarChart3 size={18} />,
    group: "Market" as NavigationGroup,
    shortcut: "G O A",
  },

// ═══ AI ═════════════════════════════════════════════════════
  {
    id: "backtesting",
    label: "Backtesting",
    path: "/backtesting",
    icon: <BookOpen size={18} />,
    group: "AI" as NavigationGroup,
    shortcut: "G B",
  },

  // ═══ System ═════════════════════════════════════════════════
  {
    id: "monitoring",
    label: "Monitoring",
    path: "/monitoring",
    icon: <Activity size={18} />,
    group: "System" as NavigationGroup,
    shortcut: "G S",
  },
  {
    id: "settings",
    label: "Settings",
    path: "/settings",
    icon: <Settings size={18} />,
    group: "System" as NavigationGroup,
    shortcut: "G ,",
  },
];

// ── Helper to get modules by group ─────────────────────────────────

export function getModulesByGroup(): Record<NavigationGroup, NavigationModule[]> {
  const grouped: Record<NavigationGroup, NavigationModule[]> = {
    Trading: [],
    Market: [],
    AI: [],
    System: [],
  };

  for (const mod of NAVIGATION_MODULES) {
    grouped[mod.group].push(mod);
  }

  return grouped;
}

// ── Helper to find a module by path ────────────────────────────────

export function findModuleByPath(path: string): NavigationModule | undefined {
  return NAVIGATION_MODULES.find((m) => m.path === path);
}

