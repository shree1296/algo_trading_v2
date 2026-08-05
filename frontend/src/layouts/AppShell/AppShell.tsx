import type { ReactNode } from "react";
import { Outlet } from "react-router-dom";
import { ShellProvider } from "./context/ShellContext";
import { NavigationDrawer } from "./Navigation/NavigationDrawer";
import { GlobalHeader } from "./Header/GlobalHeader";
import { StatusBar } from "./Footer/StatusBar";
import { DeveloperConsole } from "./DeveloperConsole/DeveloperConsole";
import { CommandPalette } from "./CommandPalette/CommandPalette";

/**
 * AppShell — Application Shell
 *
 * Owns ONLY:
 * - Navigation drawer (floating, toggled by the ☰ header button)
 * - Global header
 * - Status bar footer
 * - Developer console drawer
 * - Command palette overlay
 * - <Outlet /> for page content
 *
 * Does NOT own:
 * - Business providers (DashboardProvider, OptionAnalyticsProvider, etc.)
 * - Data fetching
 * - Dashboard refresh management
 *
 * Every page renders inside <Outlet /> and owns its own business logic.
 */
function ShellLayout() {
  return (
    <div
      style={{
        height: "100vh",
        width: "100%",
        display: "flex",
        background: "#050A14",
        color: "#F8FAFC",
        overflow: "hidden",
      }}
    >
      {/* Main area */}
      <div
        style={{
          flex: 1,
          display: "flex",
          flexDirection: "column",
          overflow: "hidden",
          minWidth: 0,
        }}
      >
        {/* Header */}
        <GlobalHeader />

        {/* Page content — scroll container is managed by each page component */}
        <main
          style={{
            flex: 1,
            display: "flex",
            overflow: "hidden",
            minHeight: 0,
            minWidth: 0,
            position: "relative",
          }}
        >
          <Outlet />
        </main>

        {/* Status bar */}
        <StatusBar />
      </div>

      {/* Navigation drawer overlay */}
      <NavigationDrawer />

      {/* Developer console drawer */}
      <DeveloperConsole />

      {/* Command palette overlay */}
      <CommandPalette />
    </div>
  );
}

/**
 * AppShellWrapper — wraps ShellProvider around the layout.
 */
export function AppShell({ children }: { children?: ReactNode }) {
  return (
    <ShellProvider>
      <ShellLayout />
      {children}
    </ShellProvider>
  );
}

export default AppShell;

