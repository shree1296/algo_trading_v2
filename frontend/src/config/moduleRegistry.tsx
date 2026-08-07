import { lazy } from "react";
import type { RouteObject } from "react-router-dom";
import { Navigate } from "react-router-dom";
import { NAVIGATION_MODULES } from "../layouts/AppShell/Navigation/modules";

// ── Lazy-loaded page imports ───────────────────────────────────────

const MarketIntelligencePage = lazy(() => import("../market_intelligence/MarketIntelligencePage"));
const PortfolioPage = lazy(() => import("../portfolio/PortfolioPage"));
const AILearningPage = lazy(() => import("../ai_learning/AILearningPage"));
const BacktestingPage = lazy(() => import("../backtesting/BacktestingPage"));

// ── Module-to-component mapping ────────────────────────────────────

const MODULE_COMPONENTS: Record<string, ReturnType<typeof lazy>> = {
  market: MarketIntelligencePage,
  portfolio: PortfolioPage,
  learning: AILearningPage,
  backtesting: BacktestingPage,
};

// ── Build routes from module registry ──────────────────────────────

export function buildRoutes(): RouteObject[] {
  const routes: RouteObject[] = [];

  for (const mod of NAVIGATION_MODULES) {
    const Component = MODULE_COMPONENTS[mod.id];
    if (!Component || mod.disabled) continue;

    routes.push({
      path: mod.path,
      element: <Component />,
    });
  }

  routes.push({
    path: "*",
    element: <Navigate to="/" replace />,
  });

  return routes;
}

export function isRegisteredModulePath(path: string): boolean {
  return NAVIGATION_MODULES.some((m) => m.path === path);
}
