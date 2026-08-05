import React, { createContext, useContext, useCallback, useEffect, useState, type ReactNode } from "react";

// ── Types ──────────────────────────────────────────────────────────

export type ThemeMode = "dark" | "light";

export interface ShellState {
  /** Collapsed sidebar (icon-only mode) — kept for backward compatibility */
  sidebarCollapsed: boolean;
  /** Navigation drawer open state (controls the ☰ drawer visibility) */
  navigationDrawerOpen: boolean;
  /** Developer console open */
  developerConsoleOpen: boolean;
  /** Command palette open */
  commandPaletteOpen: boolean;
  /** Current theme */
  theme: ThemeMode;
  /** Whether status bar is visible */
  statusBarVisible: boolean;
  /** Fullscreen mode */
  fullscreen: boolean;
}

export interface ShellActions {
  toggleSidebar: () => void;
  setSidebarCollapsed: (collapsed: boolean) => void;
  setNavigationDrawerOpen: (open: boolean) => void;
  toggleDeveloperConsole: () => void;
  setDeveloperConsoleOpen: (open: boolean) => void;
  toggleCommandPalette: () => void;
  setCommandPaletteOpen: (open: boolean) => void;
  setTheme: (theme: ThemeMode) => void;
  toggleTheme: () => void;
  toggleStatusBar: () => void;
  toggleFullscreen: () => void;
}

type ShellContextValue = ShellState & ShellActions;

// ── Defaults ───────────────────────────────────────────────────────

const DEFAULT_STATE: ShellState = {
  sidebarCollapsed: false,
  navigationDrawerOpen: false,
  developerConsoleOpen: false,
  commandPaletteOpen: false,
  theme: "dark",
  statusBarVisible: true,
  fullscreen: false,
};

// ── Context ────────────────────────────────────────────────────────

const ShellContext = createContext<ShellContextValue | null>(null);

// ── Provider ───────────────────────────────────────────────────────

export function ShellProvider({ children }: { children: ReactNode }) {
  const [state, setState] = useState<ShellState>(() => {
    try {
      const saved = localStorage.getItem("app-shell-state");
      if (saved) {
        return { ...DEFAULT_STATE, ...JSON.parse(saved) };
      }
    } catch {
      // ignore
    }
    return DEFAULT_STATE;
  });

  // Persist to localStorage on change
  useEffect(() => {
    localStorage.setItem("app-shell-state", JSON.stringify(state));
  }, [state]);

  // ── Actions ─────────────────────────────────────────────────

/** toggleSidebar — kept for backward compatibility; now drives the navigation drawer. */
  const toggleSidebar = useCallback(() => {
    setState((s) => ({ ...s, navigationDrawerOpen: !s.navigationDrawerOpen }));
  }, []);

  const setSidebarCollapsed = useCallback((collapsed: boolean) => {
    setState((s) => ({ ...s, sidebarCollapsed: collapsed }));
  }, []);

  const setNavigationDrawerOpen = useCallback((open: boolean) => {
    setState((s) => ({ ...s, navigationDrawerOpen: open }));
  }, []);

  const toggleDeveloperConsole = useCallback(() => {
    setState((s) => ({ ...s, developerConsoleOpen: !s.developerConsoleOpen }));
  }, []);

  const setDeveloperConsoleOpen = useCallback((open: boolean) => {
    setState((s) => ({ ...s, developerConsoleOpen: open }));
  }, []);

  const toggleCommandPalette = useCallback(() => {
    setState((s) => ({ ...s, commandPaletteOpen: !s.commandPaletteOpen }));
  }, []);

  const setCommandPaletteOpen = useCallback((open: boolean) => {
    setState((s) => ({ ...s, commandPaletteOpen: open }));
  }, []);

  const setTheme = useCallback((theme: ThemeMode) => {
    setState((s) => ({ ...s, theme }));
    document.documentElement.setAttribute("data-theme", theme);
  }, []);

  const toggleTheme = useCallback(() => {
    setState((s) => {
      const next = s.theme === "dark" ? "light" : "dark";
      document.documentElement.setAttribute("data-theme", next);
      return { ...s, theme: next };
    });
  }, []);

  const toggleStatusBar = useCallback(() => {
    setState((s) => ({ ...s, statusBarVisible: !s.statusBarVisible }));
  }, []);

  const toggleFullscreen = useCallback(() => {
    setState((s) => ({ ...s, fullscreen: !s.fullscreen }));
  }, []);

  // ── Global keyboard shortcuts ───────────────────────────────

  useEffect(() => {
    const handler = (e: KeyboardEvent) => {
      // Ctrl+Shift+D → Developer Console
      if (e.ctrlKey && e.shiftKey && e.key === "D") {
        e.preventDefault();
        toggleDeveloperConsole();
      }
      // Ctrl+K → Command Palette
      if (e.ctrlKey && e.key === "k") {
        e.preventDefault();
        toggleCommandPalette();
      }
// Escape → Close drawers
      if (e.key === "Escape") {
        if (state.navigationDrawerOpen) {
          setNavigationDrawerOpen(false);
        }
        if (state.commandPaletteOpen) {
          setCommandPaletteOpen(false);
        }
        if (state.developerConsoleOpen) {
          setDeveloperConsoleOpen(false);
        }
      }
    };

    window.addEventListener("keydown", handler);
    return () => window.removeEventListener("keydown", handler);
  }, [
    state.navigationDrawerOpen,
    state.commandPaletteOpen,
    state.developerConsoleOpen,
    toggleCommandPalette,
    toggleDeveloperConsole,
    setNavigationDrawerOpen,
    setCommandPaletteOpen,
    setDeveloperConsoleOpen,
  ]);

  // ── Initialize theme on mount ───────────────────────────────

  useEffect(() => {
    document.documentElement.setAttribute("data-theme", state.theme);
  }, []);

const value: ShellContextValue = {
    ...state,
    toggleSidebar,
    setSidebarCollapsed,
    setNavigationDrawerOpen,
    toggleDeveloperConsole,
    setDeveloperConsoleOpen,
    toggleCommandPalette,
    setCommandPaletteOpen,
    setTheme,
    toggleTheme,
    toggleStatusBar,
    toggleFullscreen,
  };

  return <ShellContext.Provider value={value}>{children}</ShellContext.Provider>;
}

// ── Hook ───────────────────────────────────────────────────────────

export function useShell(): ShellContextValue {
  const ctx = useContext(ShellContext);
  if (!ctx) {
    throw new Error("useShell must be used within a ShellProvider");
  }
  return ctx;
}

