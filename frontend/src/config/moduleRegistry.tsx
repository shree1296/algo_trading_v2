import { lazy, type FC } from "react";
import type { RouteObject } from "react-router-dom";
import { Navigate } from "react-router-dom";
import { NAVIGATION_MODULES } from "../layouts/AppShell/Navigation/modules";

// ── Lazy-loaded page imports ───────────────────────────────────────

const TradingCockpit = lazy(() => import("../trading_cockpit/TradingCockpit"));
const MarketIntelligencePage = lazy(() => import("../market_intelligence/MarketIntelligencePage"));
const OpportunitiesPage = lazy(() => import("../opportunities/OpportunitiesPage"));
const OptionAnalyticsPage = lazy(() => import("../option_analytics/OptionAnalyticsPage"));
const PortfolioPage = lazy(() => import("../portfolio/PortfolioPage"));
const AILearningPage = lazy(() => import("../ai_learning/AILearningPage"));
const BacktestingPage = lazy(() => import("../backtesting/BacktestingPage"));
const MonitoringPage = lazy(() => import("../monitoring/MonitoringPage"));
const SettingsPage = lazy(() => import("../settings/SettingsPage"));

// ── Module-to-component mapping ────────────────────────────────────

const MODULE_COMPONENTS: Record<string, ReturnType<typeof lazy>> = {
  cockpit: TradingCockpit,
  market: MarketIntelligencePage,
  opportunities: OpportunitiesPage,
  options: OptionAnalyticsPage,
  portfolio: PortfolioPage,
  learning: AILearningPage,
  backtesting: BacktestingPage,
  monitoring: MonitoringPage,
  settings: SettingsPage,
};

// ── Legacy path redirects ─────────────────────────────────────────

const LEGACY_REDIRECTS: Record<string, string> = {
  "/market-intelligence": "/market",
  "/option-analytics": "/options",
  "/ai-learning": "/learning",
  "/dashboard-v2": "/",
  "/market-monitor": "/",
  "/history": "/",
};

// ── Build routes from module registry ──────────────────────────────

export function buildRoutes(): RouteObject[] {
  const routes: RouteObject[] = [];

  // Legacy redirects
  for (const [oldPath, newPath] of Object.entries(LEGACY_REDIRECTS)) {
    routes.push({
      path: oldPath,
      element: <Navigate to={newPath} replace />,
    });
  }

  // Module routes
  for (const mod of NAVIGATION_MODULES) {
    const Component = MODULE_COMPONENTS[mod.id];
    if (!Component || mod.disabled) continue;

    routes.push({
      path: mod.path,
      element: <Component />,
    });
  }

  // Fallback: redirect unknown paths to home
  routes.push({
    path: "*",
    element: <Navigate to="/" replace />,
  });

  return routes;
}

// ── Helper to check if a navigation module exists for a path ──────

export function isRegisteredModulePath(path: string): boolean {
  return NAVIGATION_MODULES.some((m) => m.path === path);
}

