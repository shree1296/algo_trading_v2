import type { ReactNode } from "react";

// ── Navigation group ───────────────────────────────────────────────

export type NavigationGroup = "Trading" | "Market" | "AI" | "System";

// ── Module descriptor ──────────────────────────────────────────────

export interface NavigationModule {
  /** Unique identifier */
  id: string;
  /** Display label */
  label: string;
  /** Route path */
  path: string;
  /** Icon element */
  icon: ReactNode;
  /** Optional badge content (number, indicator) */
  badge?: string | number;
  /** Navigation group */
  group: NavigationGroup;
  /** Whether this is the default/home route */
  isHome?: boolean;
  /** Whether this module is disabled (not yet implemented) */
  disabled?: boolean;
  /** Keyboard shortcut hint */
  shortcut?: string;
}

