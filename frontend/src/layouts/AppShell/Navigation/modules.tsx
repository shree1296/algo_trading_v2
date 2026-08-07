import {
  LayoutDashboard,
  TrendingUp,
  Briefcase,
  BrainCircuit,
  BookOpen,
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
    id: "portfolio",
    label: "Portfolio",
    path: "/portfolio",
    icon: <Briefcase size={18} />,
    group: "Trading" as NavigationGroup,
    shortcut: "G P",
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

  // ═══ AI ═════════════════════════════════════════════════════
  {
    id: "learning",
    label: "AI Learning",
    path: "/learning",
    icon: <BrainCircuit size={18} />,
    group: "AI" as NavigationGroup,
    shortcut: "G L",
  },
  {
    id: "backtesting",
    label: "Backtesting",
    path: "/backtesting",
    icon: <BookOpen size={18} />,
    group: "AI" as NavigationGroup,
    shortcut: "G B",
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
